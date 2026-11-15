# Spec — Visual refresh for Xe X frontend

## Goal

Make the existing customer and staff interfaces feel cohesive, clear, and production-ready by applying a Tabler-informed visual system to the current Next.js UI.

## Scope

- Refresh shared color, type, spacing, surface, border, focus, and motion tokens.
- Improve existing shared header, navigation, footer, buttons, panels, forms, tables, chat surfaces, and status states.
- Refine the home hero, process cards, and featured vehicle cards while keeping their current data flow.
- Keep the current light theme and support existing responsive behavior.

## Acceptance criteria

1. Existing routes, labels, URL structure, form names, API contracts, permissions, and user actions remain unchanged.
2. All existing UI data, source/date labels, estimates, empty/loading/error states retain their meaning; no new metrics, claims, or mock vehicle specifications are introduced.
3. Shared pages use one coherent Tabler-informed token palette, comfortable spacing, clear text hierarchy, restrained surfaces, and consistent controls.
4. Public and staff layouts remain usable on narrow screens and by keyboard; visible focus and reduced-motion preferences are respected.
5. The frontend type-checks/builds and the updated home view is visually inspected at desktop and mobile widths.

## Design decisions

- Preserve the current product layout and behavior; this is a visual refresh, not a route or information-architecture rewrite.
- Use the existing semantic CSS class system and define Tabler-compatible `--tblr-*` theme tokens locally; do not add a runtime dependency solely for styling.
- Use a single blue primary for actions; reserve green, amber, and red for semantic status. Use neutral surfaces and subtle borders/shadows.
- Remove decorative effects that reduce legibility, including uppercase display copy with heavy text shadow or stroke.
- Keep illustration content generic unless it is backed by current catalog data; do not present passenger-car models as electric motorcycles.

## Out of scope

- Feature behavior, business copy beyond correcting misleading hero placeholder labels, API/service logic, authentication, route changes, dark mode, and new analytics or product claims.
