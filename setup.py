#!/usr/bin/env python3
"""
Setup script for Session Management Dashboard
This script helps with initial setup and configuration.
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path


def install_requirements():
    """Install required Python packages"""
    print("Installing required packages...")
    # Try to use uv first, fall back to pip if needed
    try:
        subprocess.check_call(["uv", "pip", "install", "-r", "requirements.txt"])
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("uv not found or failed, falling back to pip...")
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"]
        )
    print("Requirements installed successfully!")


def check_database_connection():
    """Check if database connection is available"""
    import psycopg2
    from config_dashboard import config

    try:
        conn = psycopg2.connect(
            host=config.db_host,
            port=config.db_port,
            database=config.db_name,
            user=config.db_user,
            password=config.db_password,
        )
        print("✓ Database connection successful")
        conn.close()
        return True
    except Exception as e:
        print(f"✗ Database connection failed: {e}")
        return False


def verify_session_storage():
    """Verify opencode session storage paths exist"""
    from config_dashboard import config

    session_path = Path(config.session_storage_path)
    part_path = Path(config.part_storage_path)

    if session_path.exists():
        print(f"✓ Session storage path exists: {session_path}")
    else:
        print(f"✗ Session storage path does not exist: {session_path}")
        return False

    if part_path.exists():
        print(f"✓ Part storage path exists: {part_path}")
    else:
        print(f"✗ Part storage path does not exist: {part_path}")
        return False

    return True


def verify_agents_directory():
    """Verify that the original agents directory is accessible"""
    agents_path = Path(__file__).parent.parent / "agent0" / "agents"

    if agents_path.exists():
        print(f"✓ Original agents directory found: {agents_path}")
        return True
    else:
        print(f"✗ Original agents directory not found: {agents_path}")
        print(
            "  Please ensure the agent0 directory with agents exists in the parent directory"
        )
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Setup script for Session Management Dashboard"
    )
    parser.add_argument("--install", action="store_true", help="Install requirements")
    parser.add_argument(
        "--check", action="store_true", help="Check system configuration"
    )
    parser.add_argument("--all", action="store_true", help="Run all setup steps")

    args = parser.parse_args()

    # Change to the session-management directory
    os.chdir(Path(__file__).parent)

    if args.install or args.all:
        print("=== Installing requirements ===")
        install_requirements()
        print()

    if args.check or args.all:
        print("=== Checking system configuration ===")
        db_ok = check_database_connection()
        storage_ok = verify_session_storage()
        agents_ok = verify_agents_directory()

        print()
        print("=== Configuration Summary ===")
        print(f"Database Connection: {'✓' if db_ok else '✗'}")
        print(f"Session Storage: {'✓' if storage_ok else '✗'}")
        print(f"Agents Directory: {'✓' if agents_ok else '✗'}")

        if db_ok and storage_ok and agents_ok:
            print("\n✓ All checks passed! The system is ready to run.")
            print("\nTo start the dashboard:")
            print("  1. Start the API: cd dashboard && python main.py")
            print(
                "  2. In another terminal, start the UI: streamlit run streamlit_dashboard.py"
            )
        else:
            print(
                "\n✗ Some checks failed. Please fix the issues before running the dashboard."
            )
            sys.exit(1)


if __name__ == "__main__":
    main()
