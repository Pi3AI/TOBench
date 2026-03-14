import os
import shutil

# Configuration
SOURCE_BASE = "/storage/liuzq/TOBench/tasks"
TARGET_BASE = "/storage/liuzq/TOBench/qwen35"

CATEGORIES = [
    "Customer_Service_LIU",
    "Customer_Service_TAN",
    "Intelligent_Creation_LIU",
    "Intelligent_Creation_TAN"
]

# Subfolders to copy (based on Decoration-Chrismas structure)
SUBFOLDERS_TO_COPY = [
    "docs",
    "evaluation",
    "groundtruth_workspace",
    "initial_workspace"
]

def migrate_tasks():
    print(f"Starting migration from {SOURCE_BASE} to {TARGET_BASE}")
    
    for category in CATEGORIES:
        source_cat_path = os.path.join(SOURCE_BASE, category)
        target_cat_path = os.path.join(TARGET_BASE, category)
        
        if not os.path.exists(source_cat_path):
            print(f"Warning: Source category not found: {source_cat_path}")
            continue
            
        if not os.path.exists(target_cat_path):
            print(f"Warning: Target category not found: {target_cat_path}")
            continue
            
        print(f"\nProcessing category: {category}")
        
        # List tasks in source category
        try:
            tasks = [d for d in os.listdir(source_cat_path) if os.path.isdir(os.path.join(source_cat_path, d))]
        except Exception as e:
            print(f"Error listing directory {source_cat_path}: {e}")
            continue
            
        for task_name in tasks:
            source_task_path = os.path.join(source_cat_path, task_name)
            target_task_path = os.path.join(target_cat_path, task_name)
            
            # Check if task exists in target
            if not os.path.exists(target_task_path):
                # Optionally create it, or skip? 
                # The prompt says "migrate to... same named task", implying it should exist or be created.
                # Usually migration implies we want to move data there. I'll create it if it doesn't exist 
                # to ensure we don't miss anything, or strictly follow "target folder ... same named task".
                # If the target is a "run" directory (kimik25 sounds like a run/experiment dir), 
                # maybe it only has some tasks.
                # However, usually we want to populate the experiment dir.
                # I will assume we should only copy if the destination task folder exists OR create it?
                # "同名任务中" suggests the task container is the target.
                # If kimik25 is an experiment output, maybe we shouldn't create new task folders if they aren't part of the experiment.
                # BUT, looking at the ls of kimik25 earlier, it seems to have many tasks.
                # Let's check if `Decoration-Gallery_Photo` exists in both.
                # I'll stick to: If target task folder exists, copy. If not, I'll skip and log it, to be safe.
                # Wait, usually "migrate" means "put it there".
                # Let's look at `kimik25` again. It has `Customer_Service_LIU`.
                # I will create the task folder if it doesn't exist, just in case.
                # Actually, if I look at the user request: "subfolders ... migrate to ...同名任务中"
                # If the task doesn't exist in kimik25, I probably should create the task folder so I can put the subfolders in it.
                if not os.path.exists(target_task_path):
                     # print(f"  Skipping {task_name} (not found in target)")
                     # continue
                     os.makedirs(target_task_path, exist_ok=True)

            print(f"  Migrating {task_name}...")
            
            for subfolder in SUBFOLDERS_TO_COPY:
                src_sub_path = os.path.join(source_task_path, subfolder)
                dst_sub_path = os.path.join(target_task_path, subfolder)
                
                if os.path.exists(src_sub_path):
                    if os.path.isdir(src_sub_path):
                        # Copy directory
                        try:
                            # remove destination if exists to ensure clean state? 
                            # Or merge? "migrate" usually implies overwrite/update.
                            # shutil.copytree with dirs_exist_ok=True merges.
                            if os.path.exists(dst_sub_path):
                                shutil.rmtree(dst_sub_path)
                            shutil.copytree(src_sub_path, dst_sub_path, dirs_exist_ok=True)
                            # print(f"    Copied {subfolder}")
                        except Exception as e:
                            print(f"    Error copying {subfolder}: {e}")
                    else:
                        print(f"    Skipping {subfolder} (not a directory in source)")
                else:
                    # print(f"    Skipping {subfolder} (not found in source)")
                    pass

if __name__ == "__main__":
    migrate_tasks()
