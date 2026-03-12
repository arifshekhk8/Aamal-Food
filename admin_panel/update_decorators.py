import re
import os

def update_decorators():
    # Path to the views.py file
    views_path = os.path.join(os.path.dirname(__file__), 'views.py')
    
    # Read the file content
    with open(views_path, 'r') as file:
        content = file.read()
    
    # Replace all occurrences of the old decorators with the new one
    pattern = r'@login_required\s*\n@user_passes_test\(is_admin_or_staff\)'
    replacement = '@admin_required'
    
    # Perform the replacement
    new_content = re.sub(pattern, replacement, content)
    
    # Write the updated content back to the file
    with open(views_path, 'w') as file:
        file.write(new_content)
    
    print('Decorators updated successfully!')

if __name__ == '__main__':
    update_decorators()