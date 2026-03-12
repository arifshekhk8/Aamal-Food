from django.db import models
from django.contrib.auth import get_user_model
import os
import django

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ec.settings')
django.setup()

# Import models after Django setup
from app1.models import Payment

def check_payments():
    # Get all payments
    payments = Payment.objects.all()
    print(f"Total payments: {payments.count()}")
    
    # Check payment statuses
    statuses = {}
    for payment in payments:
        status = payment.payment_status
        if status not in statuses:
            statuses[status] = 0
        statuses[status] += 1
    
    print("Payment statuses:")
    for status, count in statuses.items():
        print(f"  {status}: {count}")
    
    # Check verified payments (which should be used for completed payments)
    verified_payments = payments.filter(payment_status='verified')
    print(f"Verified payments: {verified_payments.count()}")
    
    # Print all payment details
    print("\nAll payments:")
    for payment in payments:
        print(f"ID: {payment.id}, Amount: {payment.amount}, Status: {payment.payment_status}, Method: {payment.payment_method}")
    
    # Fix the issue: If we previously updated payments to 'completed' (which is not a valid status),
    # we need to change them back to 'verified'
    completed_payments = payments.filter(payment_status='completed')
    if completed_payments.count() > 0:
        print("\nUpdating payment statuses from 'completed' to 'verified'...")
        for payment in completed_payments:
            payment.payment_status = 'verified'
            payment.save()
        print(f"Updated {completed_payments.count()} payments")
        
        # Verify the fix
        verified_payments = payments.filter(payment_status='verified')
        print(f"Verified payments after update: {verified_payments.count()}")

if __name__ == "__main__":
    check_payments()