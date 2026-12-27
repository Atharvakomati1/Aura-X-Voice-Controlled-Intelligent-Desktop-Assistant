import os
import subprocess


def find_app(app_name):
    app_name = app_name.lower().strip()
    if not app_name:
        return None

    start_menu_paths = [
        os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs"),
        os.path.expandvars(r"%PROGRAMDATA%\Microsoft\Windows\Start Menu\Programs"),
    ]

    exact_match = None
    partial_match = None

    for path in start_menu_paths:
        if not os.path.isdir(path):
            continue
        for root, _, files in os.walk(path):
            for file in files:
                if not file.lower().endswith(".lnk"):
                    continue
                stem = file[:-4].lower()
                full_path = os.path.join(root, file)
                if stem == app_name:
                    exact_match = full_path
                    break
                if partial_match is None and app_name in stem:
                    partial_match = full_path
            if exact_match:
                break
        if exact_match:
            break

    return exact_match or partial_match


def open_app(app_name):
    app_path = find_app(app_name)

    if app_path:
        try:
            os.startfile(app_path)
        except AttributeError:
            subprocess.Popen([app_path])
        return f"Opening {app_name}"
    return None