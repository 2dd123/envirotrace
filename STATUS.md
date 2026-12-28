# EnviroTrace checkpoint

**v5 · User testing · No public deployment**

Read AGENTS.md before continuing. The v5 build at ecdc1c0 adds radius CSV export. The latest change adds ongoing checkpoint instructions. Run the build and tests from README.md. Test the generated HTML through a local HTTP server.

Chromium passed the local server test including 1,318 default radius rows, ZIP 63125, benzene, a single 2023 source row, theme switching and mobile health panel interaction. Direct file navigation was blocked by the test browser policy. Real phone usability and user feedback remain open.

Next, collect feedback on finding a neighborhood, moving the pin, understanding search distance versus exposure, and distinguishing county counts from tract estimates. Check load time and small screen readability before release. Datasets are snapshots. No public launch has been approved.

## Next development checkpoint

Source commit `17435bb8bd85dd244ed0cc835af91830ad0c0b25` updates v5.template with search guidance, coordinate range validation, live search status, focus outlines and mobile input/touch sizing. Existing generated v5 HTML is unchanged and remains the last tested build. No new build or browser regression tests were run; no deployment. Next: build locally, run test.py, verify mobile layout and invalid coordinate handling, profile load time, then produce a versioned HTML and handoff. Street address geocoding remains unsupported.
