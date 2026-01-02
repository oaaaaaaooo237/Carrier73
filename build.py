import PyInstaller.__main__
import os

if __name__ == '__main__':
    # Determine the path to the main script
    current_dir = os.path.dirname(os.path.abspath(__file__))
    main_script = os.path.join(current_dir, 'main.py')
    
    icon_path = os.path.join(current_dir, 'app.ico')
    
    print(f"Building {main_script}...")
    print(f"Using icon: {icon_path}")
    
    PyInstaller.__main__.run([
        main_script,
        '--name=JasperScoreBoard',
        '--onefile',
        '--noconsole',
        '--clean',
        '--hidden-import=chinese_calendar', 
        '--hidden-import=lunarcalendar',
        '--hidden-import=sqlite3',
        f'--icon={icon_path}',
        f'--add-data={icon_path};.'
    ])
    
    print("Build complete. Check the 'dist' folder.")
