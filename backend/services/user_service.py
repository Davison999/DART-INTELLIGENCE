"""
User Profile and Access Control Service
"""
import json
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import Dict, Any, Optional, List

USER_DATA_FILE = Path(__file__).resolve().parent.parent.parent / "reports" / "user_directory.json"


class UserService:
    @staticmethod
    def _today_timestamp() -> str:
        return datetime.now().strftime("Today, %H:%M")

    @staticmethod
    def _default_user_directory() -> List[Dict[str, Any]]:
        return [
            {
                "name": "Corporate Admin",
                "email": "admin@dart.co.tz",
                "password": "admin",
                "department": "Executive Operations",
                "role": "Administrator",
                "status": "Active",
                "last_login": "Today, 08:14",
                "last_login_date": date.today().isoformat(),
                "date_created": "2025-11-01"
            },
            {
                "name": "Operations Lead",
                "email": "operator@dart.co.tz",
                "password": "operator",
                "department": "Field Operations",
                "role": "Operations Manager",
                "status": "Active",
                "last_login": "Today, 07:38",
                "last_login_date": date.today().isoformat(),
                "date_created": "2026-01-12"
            },
            {
                "name": "Analytics Specialist",
                "email": "analyst@dart.co.tz",
                "password": "analyst",
                "department": "Data Intelligence",
                "role": "Data Analyst",
                "status": "Active",
                "last_login": "Yesterday, 18:01",
                "last_login_date": (date.today() - timedelta(days=1)).isoformat(),
                "date_created": "2025-12-05"
            },
            {
                "name": "Report Viewer",
                "email": "viewer@dart.co.tz",
                "password": "viewer",
                "department": "Executive Reporting",
                "role": "Report Viewer",
                "status": "Pending",
                "last_login": "Not logged in",
                "last_login_date": "1970-01-01",
                "date_created": "2026-06-04"
            },
            {
                "name": "Station Safety Manager",
                "email": "safety.manager@dart.co.tz",
                "password": "safety",
                "department": "Station Operations",
                "role": "Operations Manager",
                "status": "Disabled",
                "last_login": "2 days ago",
                "last_login_date": (date.today() - timedelta(days=2)).isoformat(),
                "date_created": "2026-02-21"
            }
        ]

    @staticmethod
    def _normalize_user(user: Dict[str, Any]) -> Dict[str, Any]:
        normalized = dict(user or {})
        normalized.setdefault("name", "Unknown User")
        normalized.setdefault("email", "")
        
        email_clean = normalized["email"].strip().lower()
        default_pwd = "password"
        if "admin@dart.co.tz" in email_clean:
            default_pwd = "admin"
        elif "operator@dart.co.tz" in email_clean:
            default_pwd = "operator"
        elif "analyst@dart.co.tz" in email_clean:
            default_pwd = "analyst"
        elif "viewer@dart.co.tz" in email_clean:
            default_pwd = "viewer"
        elif "safety.manager@dart.co.tz" in email_clean:
            default_pwd = "safety"
            
        normalized.setdefault("password", default_pwd)
        normalized.setdefault("department", "General Management")
        normalized.setdefault("role", "Report Viewer")
        normalized.setdefault("status", "Pending")
        normalized.setdefault("last_login", "Not logged in")
        normalized.setdefault("last_login_date", "1970-01-01")
        normalized.setdefault("date_created", date.today().isoformat())
        normalized.setdefault("temporary_password", "")
        return normalized

    @staticmethod
    def _ensure_storage_file() -> None:
        USER_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        if not USER_DATA_FILE.exists():
            USER_DATA_FILE.write_text("[]", encoding="utf-8")

    @staticmethod
    def _read_user_directory() -> List[Dict[str, Any]]:
        UserService._ensure_storage_file()
        try:
            with USER_DATA_FILE.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
                if isinstance(data, list):
                    return [UserService._normalize_user(user) for user in data]
        except (json.JSONDecodeError, OSError):
            pass
        return []

    @staticmethod
    def _write_user_directory(users: List[Dict[str, Any]]) -> None:
        UserService._ensure_storage_file()
        with USER_DATA_FILE.open("w", encoding="utf-8") as handle:
            json.dump(users, handle, indent=2)

    @staticmethod
    def verify_credentials(email: str, password: str) -> Optional[Dict[str, Any]]:
        """
        Verifies login credentials and returns user details.
        """
        email_clean = email.strip().lower()
        directory = UserService.get_user_directory()
        
        user_found = None
        for u in directory:
            if u.get("email", "").strip().lower() == email_clean:
                user_found = u
                break
                
        if not user_found:
            return None
            
        # Compare password
        if user_found.get("password") != password:
            return None
            
        # Validate status
        status = user_found.get("status", "Pending")
        if status == "Pending":
            raise Exception(f"Access Denied: Your account ({email_clean}) is Pending approval.")
        elif status == "Disabled":
            raise Exception(f"Access Denied: Your account ({email_clean}) is Disabled. Please contact support.")
        elif status != "Active":
            raise Exception(f"Access Denied: Account status '{status}' does not permit sign in.")
            
        # Update last_login and last_login_date in the directory
        login_time = UserService._today_timestamp()
        user_found["last_login"] = login_time
        user_found["last_login_date"] = date.today().isoformat()
        
        # Save back to file
        UserService._write_user_directory(directory)
        
        return {
            "username": email_clean.split("@")[0],
            "name": user_found.get("name", "Unknown User"),
            "email": email_clean,
            "role": user_found.get("role", "Report Viewer"),
            "last_login": login_time
        }

    @staticmethod
    def get_user_directory() -> List[Dict[str, Any]]:
        """
        Returns the persisted enterprise user directory for the admin portal.
        """
        if not USER_DATA_FILE.exists():
            default_directory = UserService._default_user_directory()
            UserService._write_user_directory(default_directory)
            return default_directory

        users = UserService._read_user_directory()
        # Save back the users to migrate older directories without password fields
        UserService._write_user_directory(users)
        return users

    @staticmethod
    def add_user(user: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Adds a new user record to the persisted directory."""
        normalized_user = UserService._normalize_user(user)
        email = normalized_user.get("email", "").strip().lower()
        if not email:
            return None

        directory = UserService.get_user_directory()
        if any(existing.get("email", "").strip().lower() == email for existing in directory):
            return None

        directory.append(normalized_user)
        UserService._write_user_directory(directory)
        return normalized_user

    @staticmethod
    def update_user(user: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Adds or replaces a user record by email."""
        normalized_user = UserService._normalize_user(user)
        email = normalized_user.get("email", "").strip().lower()
        if not email:
            return None

        directory = UserService.get_user_directory()
        updated = False
        for index, existing in enumerate(directory):
            if existing.get("email", "").strip().lower() == email:
                directory[index] = normalized_user
                updated = True
                break

        if not updated:
            directory.append(normalized_user)

        UserService._write_user_directory(directory)
        return normalized_user

    @staticmethod
    def delete_user(email: str) -> bool:
        """Deletes a user record by email address."""
        directory = UserService.get_user_directory()
        email_key = email.strip().lower()
        filtered_directory = [
            existing for existing in directory
            if existing.get("email", "").strip().lower() != email_key
        ]
        if len(filtered_directory) != len(directory):
            UserService._write_user_directory(filtered_directory)
            return True
        return False

    @staticmethod
    def get_role_permissions(role: str) -> dict:
        """
        Exposes authorization matrices and module access for enterprise roles.
        """
        role_access = {
            "Administrator": {
                "permissions": {
                    "Executive Dashboard": True,
                    "Passenger Analysis": True,
                    "Executive Reporting Center": True,
                    "Data Import & Validation": True,
                    "User Management": True,
                    "Settings": True
                },
                "modules": [
                    "Executive Dashboard",
                    "Passenger Analysis",
                    "Executive Reporting Center",
                    "Data Import & Validation",
                    "User Management",
                    "Settings"
                ]
            },
            "Operations Manager": {
                "permissions": {
                    "Executive Dashboard": True,
                    "Passenger Analysis": True,
                    "Executive Reporting Center": True,
                    "Data Import & Validation": True,
                    "User Management": False,
                    "Settings": False
                },
                "modules": [
                    "Executive Dashboard",
                    "Passenger Analysis",
                    "Executive Reporting Center",
                    "Data Import & Validation"
                ]
            },
            "Data Analyst": {
                "permissions": {
                    "Passenger Analysis": True,
                    "Data Import": True,
                    "Reports": True,
                    "User Management": False,
                    "Settings": False
                },
                "modules": [
                    "Passenger Analysis",
                    "Data Import",
                    "Reports"
                ]
            },
            "Report Viewer": {
                "permissions": {
                    "Executive Dashboard": True,
                    "Reports": True,
                    "User Management": False,
                    "Settings": False
                },
                "modules": [
                    "Executive Dashboard",
                    "Reports"
                ]
            }
        }
        return role_access.get(role, {
            "permissions": {},
            "modules": []
        })
