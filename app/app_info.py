"""Application metadata for branding, updates and packaging."""

from __future__ import annotations

APP_DISPLAY_NAME = "千星奇域工坊"
APP_BRAND_SUBTITLE = "MILIASTRA WONDERLAND WORKSHOP"
APP_DELIVERY_SLUG = "Miliastra_Wonderland_Workshop"
APP_EXECUTABLE_NAME = "Miliastra_Wonderland_Workshop.exe"
APP_TOOLS_EXECUTABLE_NAME = "Miliastra_Wonderland_Workshop_Tools.exe"

# Upstream repository used by the in-app update check flow.
APP_REPO_FULL_NAME = "AyayaXiaowang/Miliastra_Wonderland_Workshop"
APP_REPO_URL = "https://github.com/AyayaXiaowang/Miliastra_Wonderland_Workshop"

# Update policy:
# - latest_release_version: compare local version text with the latest GitHub release tag.
APP_UPDATE_CHECK_MODE = "latest_release_version"

# Local app version. Release builds should keep this in sync with the GitHub release tag.
APP_VERSION = "0.1.0-beta"


__all__ = [
    "APP_DISPLAY_NAME",
    "APP_BRAND_SUBTITLE",
    "APP_DELIVERY_SLUG",
    "APP_EXECUTABLE_NAME",
    "APP_TOOLS_EXECUTABLE_NAME",
    "APP_REPO_FULL_NAME",
    "APP_REPO_URL",
    "APP_UPDATE_CHECK_MODE",
    "APP_VERSION",
]
