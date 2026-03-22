
import os
import shutil
import categories_config as cfg

LABELED_DIR = "labeled_dataset"

def organize():
    print("Starting folder organization...")
    
    # Get mapping of subcategory -> domain
    subcat_to_domain = {}
    for d_key, d_data in cfg.DOMAINS.items():
        for sub_key in d_data.get('subcategories', {}):
            subcat_to_domain[sub_key] = d_key
            
    # List top level folders in labeled_dataset
    items = os.listdir(LABELED_DIR)
    
    for item in items:
        item_path = os.path.join(LABELED_DIR, item)
        if not os.path.isdir(item_path):
            continue
            
        # Check if this folder is actually a subcategory leaked to root
        if item in subcat_to_domain:
            domain = subcat_to_domain[item]
            target_parent = os.path.join(LABELED_DIR, domain)
            target_path = os.path.join(target_parent, item)
            
            # Create domain folder if not exists
            if not os.path.exists(target_parent):
                os.makedirs(target_parent)
                print(f"Created domain folder: {target_parent}")
                
            if target_path == item_path:
                continue # Already in correct place (shouldn't happen based on list)
                
            print(f"Moving leaked category '{item}' -> '{domain}/{item}'")
            
            # Merge if target exists
            if os.path.exists(target_path):
                files = os.listdir(item_path)
                for f in files:
                    src = os.path.join(item_path, f)
                    dst = os.path.join(target_path, f)
                    if os.path.isfile(src):
                        shutil.move(src, dst)
                os.rmdir(item_path)
            else:
                shutil.move(item_path, target_path)
                
    print("Organization complete.")

if __name__ == "__main__":
    organize()
