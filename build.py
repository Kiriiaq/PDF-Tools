#!/usr/bin/env python3
"""
Build script for PDF Tools Pro
Creates production and debug executables using PyInstaller
"""

import subprocess
import sys
import os
import shutil
from pathlib import Path


def clean_build_artifacts():
    """Remove build artifacts from previous builds."""
    project_root = Path(__file__).parent

    dirs_to_remove = ['build', 'dist', '__pycache__']

    for dir_name in dirs_to_remove:
        dir_path = project_root / dir_name
        if dir_path.exists():
            print(f"Removing {dir_path}...")
            shutil.rmtree(dir_path)

    # Remove .pyc files recursively
    for pyc_file in project_root.rglob('*.pyc'):
        pyc_file.unlink()

    # Remove __pycache__ directories recursively
    for pycache_dir in project_root.rglob('__pycache__'):
        shutil.rmtree(pycache_dir)

    print("Build artifacts cleaned.")


def build_executable(spec_file: str, name: str):
    """Build executable from spec file."""
    print(f"\n{'='*60}")
    print(f"Building {name}...")
    print(f"{'='*60}\n")

    try:
        result = subprocess.run(
            [sys.executable, '-m', 'PyInstaller', spec_file, '--clean'],
            check=True,
            cwd=Path(__file__).parent
        )
        print(f"\n{name} build completed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"\nError building {name}: {e}")
        return False
    except FileNotFoundError:
        print("\nPyInstaller not found. Install it with: pip install pyinstaller")
        return False


def main():
    """Main build function."""
    print("PDF Tools Pro - Build Script")
    print("="*60)

    # Check for PyInstaller
    try:
        import PyInstaller
        print(f"PyInstaller version: {PyInstaller.__version__}")
    except ImportError:
        print("PyInstaller not installed. Installing...")
        subprocess.run([sys.executable, '-m', 'pip', 'install', 'pyinstaller'])

    # Parse arguments
    build_debug = '--debug' in sys.argv or '-d' in sys.argv
    build_prod = '--production' in sys.argv or '-p' in sys.argv
    clean_only = '--clean' in sys.argv or '-c' in sys.argv
    build_all = not (build_debug or build_prod) or '--all' in sys.argv

    # Clean build artifacts
    if clean_only or '--clean' in sys.argv:
        clean_build_artifacts()
        if clean_only:
            return

    project_root = Path(__file__).parent
    success = True

    # Build debug version
    if build_debug or build_all:
        spec_file = project_root / 'build_debug.spec'
        if spec_file.exists():
            if not build_executable(str(spec_file), "Debug"):
                success = False
        else:
            print(f"Spec file not found: {spec_file}")
            success = False

    # Build production version
    if build_prod or build_all:
        spec_file = project_root / 'build_production.spec'
        if spec_file.exists():
            if not build_executable(str(spec_file), "Production"):
                success = False
        else:
            print(f"Spec file not found: {spec_file}")
            success = False

    # Summary
    print("\n" + "="*60)
    if success:
        print("Build completed successfully!")
        print("\nExecutables location:")
        dist_dir = project_root / 'dist'
        if dist_dir.exists():
            for exe in dist_dir.glob('*.exe'):
                print(f"  - {exe}")
    else:
        print("Build completed with errors.")
    print("="*60)


if __name__ == '__main__':
    main()
