"""
Management command to create demo data for the NGO system.
Run: python manage.py seed_demo_data
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import date, timedelta
import random
from decimal import Decimal


class Command(BaseCommand):
    help = 'Seeds the database with demo data'

    def handle(self, *args, **kwargs):
        from accounts.models import CustomUser
        from donations.models import Donor, Donation, Project, FundAllocation, Expense, AvailableBalance

        self.stdout.write('Creating demo users...')

        # Create admin
        admin, created = CustomUser.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@hopefoundation.org',
                'first_name': 'Super',
                'last_name': 'Admin',
                'role': 'admin',
                'is_staff': True,
                'is_superuser': True,
            }
        )
        if created:
            admin.set_password('admin123')
            admin.save()
            self.stdout.write(self.style.SUCCESS('  ✓ Admin created (admin/admin123)'))

        # Finance Manager
        finance, created = CustomUser.objects.get_or_create(
            username='finance',
            defaults={
                'email': 'finance@hopefoundation.org',
                'first_name': 'Priya',
                'last_name': 'Sharma',
                'role': 'finance_manager',
            }
        )
        if created:
            finance.set_password('finance123')
            finance.save()
            self.stdout.write(self.style.SUCCESS('  ✓ Finance Manager created (finance/finance123)'))

        # Project Manager
        pm, created = CustomUser.objects.get_or_create(
            username='projectmgr',
            defaults={
                'email': 'pm@hopefoundation.org',
                'first_name': 'Rahul',
                'last_name': 'Verma',
                'role': 'project_manager',
            }
        )
        if created:
            pm.set_password('project123')
            pm.save()
            self.stdout.write(self.style.SUCCESS('  ✓ Project Manager created (projectmgr/project123)'))

        # Auditor
        auditor, created = CustomUser.objects.get_or_create(
            username='auditor',
            defaults={
                'email': 'auditor@hopefoundation.org',
                'first_name': 'Anita',
                'last_name': 'Kumar',
                'role': 'auditor',
            }
        )
        if created:
            auditor.set_password('auditor123')
            auditor.save()
            self.stdout.write(self.style.SUCCESS('  ✓ Auditor created (auditor/auditor123)'))

        # Donor user
        donor_user, created = CustomUser.objects.get_or_create(
            username='donor1',
            defaults={
                'email': 'donor@example.com',
                'first_name': 'Arun',
                'last_name': 'Kapoor',
                'role': 'donor',
                'phone': '+91 9876543210',
            }
        )
        if created:
            donor_user.set_password('donor123')
            donor_user.save()
            self.stdout.write(self.style.SUCCESS('  ✓ Donor created (donor1/donor123)'))

        # Create Donors
        self.stdout.write('Creating donors...')
        donors_data = [
            ('Arun Kapoor', 'donor@example.com', '+91 9876543210', donor_user),
            ('Sunita Gupta', 'sunita.g@gmail.com', '+91 9123456780', None),
            ('Rajesh Mehta', 'rmehta@company.com', '+91 9000012345', None),
            ('Priya Nair', 'priya.nair@email.com', '+91 8765432109', None),
            ('Global Corp Ltd', 'csr@globalcorp.com', '+91 1800001234', None),
        ]
        
        created_donors = []
        for name, email, phone, user in donors_data:
            donor, _ = Donor.objects.get_or_create(
                email=email,
                defaults={'name': name, 'phone': phone, 'user': user}
            )
            created_donors.append(donor)

        # Create Projects
        self.stdout.write('Creating projects...')
        projects_data = [
            {
                'name': 'Clean Water Initiative',
                'description': 'Providing clean drinking water to rural villages in Rajasthan by installing water purification systems and deep bore wells.',
                'status': 'active',
                'start_date': date.today() - timedelta(days=90),
                'estimated_budget': Decimal('500000'),
                'location': 'Rajasthan, India',
                'manager': pm,
            },
            {
                'name': 'Girls Education Program',
                'description': 'Scholarship and mentorship program for underprivileged girls to ensure access to quality education from primary to higher education.',
                'status': 'active',
                'start_date': date.today() - timedelta(days=60),
                'estimated_budget': Decimal('300000'),
                'location': 'Uttar Pradesh, India',
                'manager': pm,
            },
            {
                'name': 'Healthcare Mobile Unit',
                'description': 'Mobile healthcare units providing free medical checkups, medicines, and specialist consultations to remote communities.',
                'status': 'active',
                'start_date': date.today() - timedelta(days=45),
                'estimated_budget': Decimal('800000'),
                'location': 'Maharashtra, India',
                'manager': pm,
            },
            {
                'name': 'Tree Plantation Drive',
                'description': 'Environmental initiative to plant 100,000 trees across deforested areas to combat climate change.',
                'status': 'planning',
                'start_date': date.today() + timedelta(days=30),
                'estimated_budget': Decimal('150000'),
                'location': 'Karnataka, India',
                'manager': pm,
            },
        ]
        
        created_projects = []
        for pdata in projects_data:
            project, _ = Project.objects.get_or_create(
                name=pdata['name'],
                defaults={**pdata, 'created_by': admin}
            )
            created_projects.append(project)

        # Create Donations
        self.stdout.write('Creating donations...')
        donation_amounts = [5000, 10000, 25000, 15000, 50000, 8000, 20000, 75000, 12000, 30000]
        
        for i, amount in enumerate(donation_amounts):
            donor = created_donors[i % len(created_donors)]
            project = created_projects[i % len(created_projects)] if i % 3 == 0 else None
            
            Donation.objects.get_or_create(
                donor=donor,
                amount=Decimal(str(amount)),
                payment_date=timezone.now() - timedelta(days=random.randint(1, 60)),
                defaults={
                    'category': 'project_specific' if project else 'general',
                    'project': project,
                    'payment_method': random.choice(['online', 'bank_transfer', 'upi', 'cheque']),
                    'payment_status': 'completed',
                    'created_by': admin,
                }
            )

        # Update balance
        AvailableBalance.update_balance()

        # Create Fund Allocations
        self.stdout.write('Creating fund allocations...')
        active_projects = [p for p in created_projects if p.status == 'active']
        for project in active_projects:
            alloc_amount = project.estimated_budget * Decimal('0.6')
            alloc, created = FundAllocation.objects.get_or_create(
                project=project,
                defaults={
                    'amount': alloc_amount,
                    'purpose': f'Initial fund allocation for {project.name}',
                    'status': 'approved',
                    'requested_by': pm,
                    'approved_by': finance,
                    'approval_date': timezone.now() - timedelta(days=30),
                }
            )
            if created:
                project.allocated_budget = alloc_amount
                project.save(update_fields=['allocated_budget'])

        # Create Expenses
        self.stdout.write('Creating expenses...')
        expense_data = [
            ('Water pump equipment', 'equipment', 45000, active_projects[0] if active_projects else None),
            ('Pipes and fittings', 'materials', 28000, active_projects[0] if active_projects else None),
            ('Scholarship payments Q1', 'services', 60000, active_projects[1] if len(active_projects) > 1 else None),
            ('Medical supplies', 'materials', 35000, active_projects[2] if len(active_projects) > 2 else None),
            ('Vehicle fuel charges', 'travel', 12000, active_projects[2] if len(active_projects) > 2 else None),
            ('Staff salaries', 'staff', 80000, active_projects[0] if active_projects else None),
        ]
        
        for title, category, amount, project in expense_data:
            if project:
                Expense.objects.get_or_create(
                    project=project,
                    title=title,
                    defaults={
                        'description': f'Expense for {project.name}',
                        'amount': Decimal(str(amount)),
                        'category': category,
                        'expense_date': date.today() - timedelta(days=random.randint(1, 20)),
                        'status': 'approved',
                        'submitted_by': pm,
                        'approved_by': finance,
                    }
                )

        # Update project spending
        for project in created_projects:
            project.update_spent()

        AvailableBalance.update_balance()

        self.stdout.write(self.style.SUCCESS('\n✅ Demo data created successfully!\n'))
        self.stdout.write('📋 Login Credentials:')
        self.stdout.write('  Admin:          admin / admin123')
        self.stdout.write('  Finance Mgr:    finance / finance123')
        self.stdout.write('  Project Mgr:    projectmgr / project123')
        self.stdout.write('  Auditor:        auditor / auditor123')
        self.stdout.write('  Donor:          donor1 / donor123')
        self.stdout.write('\n🌐 Start server: python manage.py runserver')
        self.stdout.write('🏠 Home:         http://localhost:8000/')
        self.stdout.write('👤 Donor Login:  http://localhost:8000/accounts/login/donor/')
        self.stdout.write('🏢 NGO Login:    http://localhost:8000/accounts/login/ngo/')
