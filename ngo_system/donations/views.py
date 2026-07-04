from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.core.paginator import Paginator
from .models import (Donation, Project, FundAllocation, Expense, AuditLog, 
                      AvailableBalance, Donor, Receipt, AllocationApproval)
from .forms import DonationForm, ProjectForm, FundAllocationForm, ExpenseForm, OnlineDonationForm
import json
from decimal import Decimal
from django.core.serializers.json import DjangoJSONEncoder
import json

def make_donation(request):
    quick_amounts = [100, 500, 1000, 2500, 5000, 10000]

    return render(request, "donations/make_donation.html", {
        "quick_amounts": quick_amounts
    })


def log_action(user, action_type, description, request=None, model_name='', object_id='',
               previous_value=None, new_value=None):
    ip = None
    if request:
        x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
        ip = x_forwarded.split(',')[0] if x_forwarded else request.META.get('REMOTE_ADDR')
    
    AuditLog.objects.create(
        user=user,
        action_type=action_type,
        model_name=model_name,
        object_id=str(object_id),
        previous_value=previous_value,
        new_value=new_value,
        ip_address=ip,
        description=description
    )


def home(request):
    """Public home page with transparency dashboard"""
    balance = AvailableBalance.update_balance()
    projects = Project.objects.filter(status='active')[:6]
    recent_donations = Donation.objects.filter(
        payment_status='completed'
    ).order_by('-created_at')[:5]
    
    total_donors = Donor.objects.count()
    total_projects = Project.objects.count()
    
    context = {
        'balance': balance,
        'projects': projects,
        'recent_donations': recent_donations,
        'total_donors': total_donors,
        'total_projects': total_projects,
    }
    return render(request, 'donations/home.html', context)


# ==================== DONOR PORTAL ====================

@login_required
def donor_dashboard(request):
    """Dashboard for donor users"""
    if not request.user.is_donor_role and not request.user.is_superuser:
        return redirect('ngo_dashboard')
    
    try:
        donor = Donor.objects.get(user=request.user)
        donations = Donation.objects.filter(donor=donor).order_by('-created_at')
        total_donated = donations.filter(payment_status='completed').aggregate(Sum('amount'))['amount__sum'] or 0
        
        # Fund usage for donor's donations
        project_donations = donations.filter(
            payment_status='completed',
            project__isnull=False
        ).values('project__name').annotate(total=Sum('amount'))
        
        context = {
            'donor': donor,
            'donations': donations[:10],
            'total_donated': total_donated,
            'donation_count': donations.count(),
            'project_donations': project_donations,
            'recent_receipts': Receipt.objects.filter(donation__donor=donor).order_by('-generated_at')[:5],
        }
    except Donor.DoesNotExist:
        context = {'donor': None, 'donations': [], 'total_donated': 0}
    
    return render(request, 'donations/donor_dashboard.html', context)


@login_required
def make_donation(request):
    """Donor makes a donation"""
    if request.method == 'POST':
        form = OnlineDonationForm(request.POST)
        if form.is_valid():
            try:
                donor, created = Donor.objects.get_or_create(
                    user=request.user,
                    defaults={
                        'name': request.user.get_full_name() or request.user.username,
                        'email': request.user.email,
                        'phone': request.user.phone,
                    }
                )
                
                donation = Donation.objects.create(
                    donor=donor,
                    amount=form.cleaned_data['amount'],
                    category=form.cleaned_data['category'],
                    project=form.cleaned_data.get('project'),
                    payment_method=form.cleaned_data['payment_method'],
                    payment_status='completed',  # Simplified for demo
                    notes=form.cleaned_data.get('notes', ''),
                    created_by=request.user,
                )
                
                # Generate receipt
                receipt = Receipt.objects.create(donation=donation)
                
                log_action(request.user, 'donation_created', 
                          f"Donation of ₹{donation.amount} created", request,
                          'Donation', donation.id, new_value={'amount': str(donation.amount)})
                
                messages.success(request, f'Thank you! Your donation of ₹{donation.amount} has been recorded. Transaction ID: {donation.transaction_id}')
                return redirect('donor_donation_detail', pk=donation.pk)
            except Exception as e:
                messages.error(request, f'Error processing donation: {str(e)}')
    else:
        form = OnlineDonationForm()
    
    projects = Project.objects.filter(status='active')
    return render(request, 'donations/make_donation.html', {'form': form, 'projects': projects})


@login_required
def donor_donation_detail(request, pk):
    donation = get_object_or_404(Donation, pk=pk)
    if not request.user.is_admin and donation.donor.user != request.user:
        messages.error(request, 'Access denied.')
        return redirect('donor_dashboard')
    return render(request, 'donations/donation_detail.html', {'donation': donation})


@login_required  
def my_donations(request):
    if not request.user.is_donor_role:
        return redirect('ngo_dashboard')
    
    try:
        donor = Donor.objects.get(user=request.user)
        donations = Donation.objects.filter(donor=donor).order_by('-created_at')
    except Donor.DoesNotExist:
        donations = []
    
    paginator = Paginator(donations, 10)
    page = paginator.get_page(request.GET.get('page'))
    return render(request, 'donations/my_donations.html', {'page_obj': page})


# ==================== NGO STAFF PORTAL ====================

@login_required
def ngo_dashboard(request):
    """Dashboard for NGO staff"""
    if request.user.is_donor_role and not request.user.is_superuser:
        return redirect('donor_dashboard')
    
    balance = AvailableBalance.update_balance()
    
    # Recent data
    recent_donations = Donation.objects.order_by('-created_at')[:5]
    pending_allocations = FundAllocation.objects.filter(status='pending').count()
    pending_expenses = Expense.objects.filter(status='pending').count()
    active_projects = Project.objects.filter(status='active')
    
    # Chart data
    monthly_donations = []
    for i in range(6):
        month = timezone.now() - timezone.timedelta(days=30 * i)
        total = Donation.objects.filter(
            payment_status='completed',
            created_at__month=month.month,
            created_at__year=month.year
        ).aggregate(Sum('amount'))['amount__sum'] or 0
        monthly_donations.insert(0, {'month': month.strftime('%b %Y'), 'total': float(total)})
    
    project_utilization = []
    for p in active_projects[:5]:
        project_utilization.append({
            'name': p.name,
            'allocated': float(p.allocated_budget),
            'spent': float(p.spent_amount),
            'pct': p.utilization_percentage
        })
    
    context = {
        'balance': balance,
        'recent_donations': recent_donations,
        'pending_allocations': pending_allocations,
        'pending_expenses': pending_expenses,
        'active_projects': active_projects,
        'total_donors': Donor.objects.count(),
        'total_projects': Project.objects.count(),
       'monthly_donations': json.dumps(monthly_donations, cls=DjangoJSONEncoder),
         'project_utilization': json.dumps(project_utilization),
        'recent_audit': AuditLog.objects.order_by('-timestamp')[:5],
    }
    return render(request, 'donations/ngo_dashboard.html', context)


# ==================== DONATIONS MANAGEMENT ====================

@login_required
def donation_list(request):
    if not request.user.can_view_all():
        messages.error(request, 'Access denied.')
        return redirect('ngo_dashboard')
    
    donations = Donation.objects.select_related('donor', 'project').order_by('-created_at')
    
    # Filters
    status = request.GET.get('status')
    category = request.GET.get('category')
    if status:
        donations = donations.filter(payment_status=status)
    if category:
        donations = donations.filter(category=category)
    
    paginator = Paginator(donations, 15)
    page = paginator.get_page(request.GET.get('page'))
    
    total = donations.filter(payment_status='completed').aggregate(Sum('amount'))['amount__sum'] or 0
    
    return render(request, 'donations/donation_list.html', {
        'page_obj': page, 
        'total': total,
        'status_filter': status,
        'category_filter': category,
    })


@login_required
def add_donation(request):
    if not request.user.can_view_all():
        messages.error(request, 'Access denied.')
        return redirect('ngo_dashboard')
    
    if request.method == 'POST':
        form = DonationForm(request.POST)
        if form.is_valid():
            # Get or create donor
            donor_email = request.POST.get('donor_email')
            donor_name = request.POST.get('donor_name', '')
            
            if donor_email:
                donor, _ = Donor.objects.get_or_create(
                    email=donor_email,
                    defaults={'name': donor_name, 'phone': request.POST.get('donor_phone', '')}
                )
            else:
                messages.error(request, 'Donor email is required.')
                return render(request, 'donations/add_donation.html', {'form': form})
            
            donation = form.save(commit=False)
            donation.donor = donor
            donation.created_by = request.user
            donation.save()
            
            Receipt.objects.create(donation=donation)
            log_action(request.user, 'donation_created', 
                      f"Offline donation of ₹{donation.amount} recorded for {donor.name}", 
                      request, 'Donation', donation.id)
            
            messages.success(request, f'Donation recorded. Transaction ID: {donation.transaction_id}')
            return redirect('donation_list')
    else:
        form = DonationForm()
    
    return render(request, 'donations/add_donation.html', {'form': form})


# ==================== PROJECTS ====================

@login_required
def project_list(request):
    projects = Project.objects.annotate(
        expense_count=Count('expense')
    ).order_by('-created_at')
    
    return render(request, 'donations/project_list.html', {'projects': projects})


@login_required
def project_detail(request, pk):
    project = get_object_or_404(Project, pk=pk)
    
    # Role-based access
    if request.user.is_project_manager and project.manager != request.user:
        messages.error(request, 'Access denied to this project.')
        return redirect('project_list')
    
    allocations = project.allocations.order_by('-created_at')
    expenses = project.expense_set.order_by('-created_at')
    
    return render(request, 'donations/project_detail.html', {
        'project': project,
        'allocations': allocations,
        'expenses': expenses,
    })


@login_required
def add_project(request):
    if not request.user.can_manage_projects():
        messages.error(request, 'Access denied.')
        return redirect('project_list')
    
    if request.method == 'POST':
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.created_by = request.user
            project.save()
            log_action(request.user, 'project_created', f"Project '{project.name}' created", request, 'Project', project.id)
            messages.success(request, f"Project '{project.name}' created successfully!")
            return redirect('project_detail', pk=project.pk)
    else:
        form = ProjectForm()
    
    return render(request, 'donations/add_project.html', {'form': form})


@login_required
def edit_project(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if not request.user.can_manage_projects():
        messages.error(request, 'Access denied.')
        return redirect('project_list')
    
    if request.method == 'POST':
        old_data = {'budget': str(project.estimated_budget), 'status': project.status}
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            project = form.save()
            log_action(request.user, 'project_updated', f"Project '{project.name}' updated", 
                      request, 'Project', project.id, previous_value=old_data)
            messages.success(request, 'Project updated successfully!')
            return redirect('project_detail', pk=project.pk)
    else:
        form = ProjectForm(instance=project)
    
    return render(request, 'donations/add_project.html', {'form': form, 'project': project})


# ==================== FUND ALLOCATIONS ====================

@login_required
def allocation_list(request):
    if not request.user.can_view_all():
        messages.error(request, 'Access denied.')
        return redirect('ngo_dashboard')
    
    allocations = FundAllocation.objects.select_related('project', 'requested_by', 'approved_by').order_by('-created_at')
    return render(request, 'donations/allocation_list.html', {'allocations': allocations})


@login_required
def add_allocation(request):
    if not request.user.can_manage_projects():
        messages.error(request, 'Access denied.')
        return redirect('ngo_dashboard')
    
    if request.method == 'POST':
        form = FundAllocationForm(request.POST)
        if form.is_valid():
            allocation = form.save(commit=False)
            allocation.requested_by = request.user
            allocation.save()
            
            log_action(request.user, 'allocation_created',
                      f"Fund allocation of ₹{allocation.amount} requested for {allocation.project.name}",
                      request, 'FundAllocation', allocation.id)
            
            messages.success(request, f'Fund allocation of ₹{allocation.amount} submitted for approval.')
            return redirect('allocation_list')
    else:
        form = FundAllocationForm()
    
    balance = AvailableBalance.get_balance()
    return render(request, 'donations/add_allocation.html', {'form': form, 'balance': balance})


@login_required
def approve_allocation(request, pk):
    if not request.user.can_approve_allocations():
        messages.error(request, 'Access denied.')
        return redirect('ngo_dashboard')
    
    allocation = get_object_or_404(FundAllocation, pk=pk)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        comments = request.POST.get('comments', '')
        
        if action == 'approve':
            if allocation.requires_second_approval and not allocation.approved_by:
                allocation.status = 'pending_second'
                allocation.approved_by = request.user
            else:
                allocation.status = 'approved'
                allocation.approved_by = allocation.approved_by or request.user
                allocation.second_approver = request.user if allocation.requires_second_approval else None
                allocation.approval_date = timezone.now()
            
            AllocationApproval.objects.create(
                allocation=allocation, approver=request.user,
                action='approved', comments=comments
            )
            log_action(request.user, 'allocation_approved',
                      f"Allocation of ₹{allocation.amount} approved for {allocation.project.name}",
                      request, 'FundAllocation', allocation.id)
            messages.success(request, 'Allocation approved successfully!')
        
        elif action == 'reject':
            allocation.status = 'rejected'
            allocation.rejection_reason = comments
            AllocationApproval.objects.create(
                allocation=allocation, approver=request.user,
                action='rejected', comments=comments
            )
            log_action(request.user, 'allocation_rejected',
                      f"Allocation of ₹{allocation.amount} rejected", request)
            messages.warning(request, 'Allocation rejected.')
        
        allocation.save()
        return redirect('allocation_list')
    
    return render(request, 'donations/approve_allocation.html', {'allocation': allocation})


# ==================== EXPENSES ====================

@login_required
def expense_list(request):
    if request.user.is_project_manager:
        expenses = Expense.objects.filter(project__manager=request.user)
    else:
        expenses = Expense.objects.all()
    
    expenses = expenses.select_related('project', 'submitted_by').order_by('-created_at')
    paginator = Paginator(expenses, 15)
    page = paginator.get_page(request.GET.get('page'))
    
    return render(request, 'donations/expense_list.html', {'page_obj': page})


@login_required
def add_expense(request):
    if request.method == 'POST':
        form = ExpenseForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.submitted_by = request.user
            expense.save()
            
            log_action(request.user, 'expense_added',
                      f"Expense '{expense.title}' of ₹{expense.amount} added to {expense.project.name}",
                      request, 'Expense', expense.id)
            messages.success(request, 'Expense submitted for approval.')
            return redirect('expense_list')
    else:
        form = ExpenseForm(user=request.user)
    
    return render(request, 'donations/add_expense.html', {'form': form})


@login_required
def approve_expense(request, pk):
    if not request.user.can_approve_allocations():
        messages.error(request, 'Access denied.')
        return redirect('ngo_dashboard')
    
    expense = get_object_or_404(Expense, pk=pk)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'approve':
            expense.status = 'approved'
            expense.approved_by = request.user
            expense.save()
            log_action(request.user, 'expense_approved',
                      f"Expense '{expense.title}' approved", request)
            messages.success(request, 'Expense approved.')
        elif action == 'reject':
            expense.status = 'rejected'
            expense.save()
            messages.warning(request, 'Expense rejected.')
        return redirect('expense_list')
    
    return render(request, 'donations/approve_expense.html', {'expense': expense})


# ==================== AUDIT LOG ====================

@login_required
def audit_log(request):
    if not request.user.can_view_all():
        messages.error(request, 'Access denied.')
        return redirect('ngo_dashboard')
    
    logs = AuditLog.objects.select_related('user').order_by('-timestamp')
    paginator = Paginator(logs, 20)
    page = paginator.get_page(request.GET.get('page'))
    
    return render(request, 'donations/audit_log.html', {'page_obj': page})


# ==================== API ENDPOINTS ====================

def api_balance(request):
    """Public API for transparency dashboard"""
    balance = AvailableBalance.update_balance()
    return JsonResponse({
        'total_received': float(balance.total_received),
        'total_allocated': float(balance.total_allocated),
        'total_spent': float(balance.total_spent),
        'available': float(balance.available),
    })


def api_projects(request):
    projects = Project.objects.filter(status='active').values(
        'name', 'allocated_budget', 'spent_amount', 'estimated_budget'
    )
    data = []
    for p in projects:
        pct = float(p['spent_amount']) / float(p['allocated_budget']) * 100 if p['allocated_budget'] else 0
        data.append({**{k: float(v) if hasattr(v, '__float__') else v for k, v in p.items()}, 'pct': round(pct, 2)})
    return JsonResponse({'projects': data})
