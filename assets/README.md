# DART Intelligence – Static Assets

This directory contains all static resources used throughout the DART Intelligence platform. These assets are shared across the user interface to ensure a consistent enterprise design and branding experience.

## Directory Structure

assets/
│
├── fonts/
│   Local fonts used by the application for offline rendering.
│
├── icons/
│   SVG icons, navigation icons, action icons, and corporate symbols.
│
├── illustrations/
│   Vector illustrations, empty-state graphics, onboarding images, and analytical diagrams.
│
├── images/
│   Background images, dashboard banners, transport photos, and general application images.
│
└── logos/
    Official DART Intelligence and DART branding assets.

## Asset Guidelines

- Use SVG where possible for icons and logos.
- Optimize PNG and JPG images before deployment.
- Keep filenames lowercase and use underscores (e.g., `dart_station_background.jpg`).
- Avoid duplicate assets.
- Do not store temporary or generated files in this directory.
- All branding assets should be placed only in the `logos/` folder.

## Recommended Files

logos/
- dart_logo.svg
- dart_logo_white.svg
- dart_intelligence_logo.svg

images/
- login_hero.jpg
- dashboard_banner.jpg
- station_background.jpg
- bus_terminal.jpg

icons/
- dashboard.svg
- passengers.svg
- reports.svg
- settings.svg
- logout.svg
- alert.svg

illustrations/
- empty_state.svg
- no_data.svg
- import_success.svg
- analytics_overview.svg
