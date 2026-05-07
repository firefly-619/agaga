# Miliastra Wonderland Workshop Frontend Design Brief

Paste this whole file into Stitch as the product and UI design brief.

## 0. Stitch Task

Design the next Electron frontend for **Miliastra Wonderland Workshop**.

Create a production-feeling desktop app interface, not a marketing page. The result should look like a serious Windows desktop workshop for graph editing, resource inspection, UI preview, validation, and publish jobs.

Primary output target:

- Desktop-first Electron app, 1440x900 and 1600x1000.
- React + TypeScript implementation target under `tools/electron_shell`.
- Routes: `/tools`, `/tools/:toolId`, `/workspace`.
- Visual language: calm operational workstation, readable dense information, strong shell structure, precise status feedback.

Do not design a generic SaaS dashboard. This is a specialized offline toolchain for building and publishing Genshin UGC graph workflows.

## 1. Product Identity

Product names:

- Chinese main name: `千星奇境工坊`
- English product name: `Miliastra Wonderland Workshop`
- Delivery identifier: `Miliastra_Wonderland_Workshop`
- Current shell copy often uses: `Miliastra Wonderland` and `WORKSHOP SHELL`

The product is an offline Windows desktop workshop for developing UGC node graphs, resources, UI pages, local tests, and publish artifacts. It is for creators/operators who repeatedly inspect graph structure, fix validation issues, preview UI, run local simulations, and compile/inject graph output.

The app should feel like a control room and authoring bench:

- technical but not hostile
- dense but calm
- serious enough for long sessions
- visually distinctive enough to feel like a real product, not raw internal tooling

## 2. Architecture Facts That Must Shape The UI

This project is in a dual-frontend migration phase.

Keep these boundaries clear:

- **Python remains the business source of truth.**
  Graph models, resources, validation, exporters, local simulation, and publish logic live on the Python side.
- **Electron is the new shell.**
  It owns navigation, high-frequency work surfaces, `/tools`, `/workspace`, status, Inspector, and publish job visibility.
- **PyQt companion still exists.**
  Do not imply the whole old PyQt application has been deleted. Some historical and companion behavior still lives under `app/ui`.
- **gsts publish is a Python-driven chain.**
  The frontend starts jobs and displays status; it does not reimplement compile/inject business logic.
- **bgm_synthesizer is a nested standalone repo.**
  Treat it as an adjacent music-generation tool boundary, not as a normal subfolder of the main app.

Music/BGM boundary if surfaced in UI:

- Use the project vocabulary `Melody`, `Pulse`, `Gesture`, and `Texture`.
- `Melody` means melodic/pitched musical material.
- `Pulse` means rhythm/drive.
- `Gesture` means expressive flourishes and transitions.
- `Texture` means ambience/background presence.
- Single float values in music-related controls must not exceed `100`.
- BGM generation belongs to the nested `bgm_synthesizer` repo and should appear as an adjacent tool/workflow entry, not as core Electron shell business logic.

Canonical publish chain:

1. `load_validated_graph_snapshot`
2. `export_to_gsts_ir`
3. `run_compile_inject`
4. `tools/gsts_bridge/run_gsts_bridge.mjs`
5. output `.gia`
6. optional injection into `.gil`

## 3. Current Electron Shell Surface

The current Electron app is a React + TypeScript shell using:

- Electron
- React
- TypeScript
- Vite
- Zustand
- TanStack Query
- `@xyflow/react` for the web graph canvas

The local service is a Python FastAPI server. The renderer talks to it through HTTP and WebSocket events.

Key API data surfaces:

- Session: current package, package list, current mode, available modes.
- Resource summary: templates, instances, graphs, player templates, player classes, skills, items, signals, UI layouts.
- Graph list: graph id, name, type, description, folder path, shared/package scope.
- Graph document: nodes, edges, variables, metadata, viewport, selection, edit capabilities.
- Node catalog: searchable node definitions, categories, inputs, outputs, default seeds, auto-connect hints.
- Inspector: graph metrics, node/edge focus, validation issues, references.
- Publish jobs: queued, validating, IR exported, running, completed, failed, artifact paths, logs, diagnostics.
- Tools: UI preview, UI workbench, collage preview, effect preview, local simulation.
- Event stream: service heartbeat, session changes, graph focus, graph save, publish progress, publish logs.

Current routes:

- `/tools`: Workshop dashboard and tool hub.
- `/tools/:toolId`: Same tool hub with a selected tool deck.
- `/workspace`: Shell-native graph workspace.

## 4. Design Thesis

Visual thesis:

> A dark glass-and-metal workshop shell with warm amber command energy, cool blue graph intelligence, and green/red operational states; dense enough for expert scanning, restrained enough for all-day use.

Content thesis:

> The first screen should immediately communicate package scope, route, service health, selected graph, validation state, and the next safe action.

Interaction thesis:

> Use small spatial transitions for route changes, focus jumps, inspector updates, and publish progress. Motion should clarify what changed, not decorate the screen.

## 5. Global Shell Layout

Design a persistent app shell with three zones:

1. Left navigation rail
2. Center work surface
3. Right contextual Inspector

The shell should remain stable across `/tools` and `/workspace`. The user should never feel they entered a separate app when changing routes.

### Left Navigation Rail

Purpose:

- Brand identity
- Package scope switcher
- Mode switcher
- Tool deck navigation
- Workspace entry

Must include:

- Brand mark: `MWW`
- Product title: `Miliastra Wonderland`
- Subtitle: `WORKSHOP SHELL`
- Current package name
- Package selector
- Control Rooms section
- `Blueprint Editor` entry for `/workspace`
- Mode entries: Template, Placement, Combat, Management, Project, Packages, Composite, Graph Library, Validation, Todo
- Tool Deck section
- `Workshop Dashboard` entry for `/tools`
- Tool entries grouped by preview, authoring, runtime

Design notes:

- The rail is functional, not decorative.
- It should be narrow enough to leave workspace room, but wide enough for labels and captions.
- Use icons sparingly only if they improve scanning.
- Active route state must be unmistakable.

### Top Status Bar

Purpose:

- Route orientation
- Package/mode/service state
- Selected graph focus
- One primary contextual action

Must show:

- Route title:
  - `/tools`: `Workshop Dashboard`
  - `/workspace`: `Blueprint Editor`
- Short route description
- Package status
- Mode status
- Connection status:
  - connecting
  - service online
  - polling fallback/degraded
- Selected graph focus state:
  - awaiting focus
  - focus locked
- Primary action:
  - open current graph in workspace
  - or disabled empty state when no graph is selected
- Status note fed by runtime events

### Right Inspector

Purpose:

- Show the selected tool brief on `/tools`.
- Show graph, node, edge, validation, and draft state on `/workspace`.

Inspector must adapt to context:

- Tool selected: show tool title, group, surface, availability, launch notes, command preview.
- Graph selected: show graph title, graph type, nodes, edges, variables, references, issues.
- Node selected: show node title, comment block, inline comment, input constants.
- Edge selected: show edge id, source node, target node.
- Save conflict/error: show draft recovery actions.
- Validation issues: clickable list that can focus graph/node/edge.

The Inspector should feel like a precise instrument panel.

## 6. Screen: `/tools` Workshop Dashboard

This route is the tool hub.

Primary user intent:

- See all available high-frequency tools.
- Select a tool.
- Launch embedded, external, native, or planned routes.
- Keep the active tool brief visible.

Available tool concepts:

- `UI Preview`
  - group: preview
  - surface: embedded
  - purpose: inspect UI page/control structure quickly
- `UI Workbench`
  - group: authoring
  - surface: embedded
  - purpose: browse pages and component composition
- `Collage Preview`
  - group: preview
  - surface: planned/native hint
  - purpose: preserved entry for local test chain
- `Effect Preview`
  - group: preview
  - surface: external
  - purpose: open effect preview in system browser
- `Local Simulation`
  - group: runtime
  - surface: native command
  - purpose: copy/run existing local graph simulation command

Must include:

- Tool group count
- Ready route count
- Embedded route count
- Active deck state
- Featured selected route
- Grouped tool list
- Live embedded deck area
- Empty state for non-embedded or unavailable tools
- Route status, primary action, route source
- Action buttons:
  - Open Tool
  - Open Browser
  - Copy Command
  - View Notes

Design direction:

- The `/tools` route should look like a command deck, not a card mosaic.
- The selected tool should dominate the right/center deck.
- Grouped tools should be easy to scan in rows or compact panels.
- Planned/unavailable tools should still look useful, with clear notes.

## 7. Screen: `/workspace` Blueprint Editor

This route is the graph editing workbench.

Primary user intent:

- Choose a graph.
- Inspect a graph.
- Edit nodes and edges in a shell-native canvas.
- Add nodes from a catalog.
- Review validation issues.
- Save graph document back to Python source of truth.
- Launch compile and inject publish jobs.

Must include:

- Workspace hero / orientation line
- Current graph focus
- Graph canvas stage
- Toolbar actions:
  - Add Node
  - Undo
  - Redo
  - Duplicate Node
  - Delete Selection
  - Auto Layout
  - Compile & Inject
  - Save Blueprint
- Status strip:
  - graph type
  - nodes
  - edges
  - validation issue count
  - draft state
- Graph canvas:
  - node blocks
  - input/output ports
  - directed edges
  - minimap
  - zoom controls
  - background grid/dots
  - selected/focused node highlight
  - selected/focused edge highlight
- Node catalog overlay:
  - search field
  - categories
  - node title
  - node category
  - node description
  - node type id
  - insert behavior
- Blueprint index:
  - searchable graph list
  - graph id
  - graph name
  - graph type: server/client
  - folder path
  - shared vs package scope
  - open canvas button
  - compile & inject button
- Publish queue:
  - recent jobs
  - job status timeline
  - diagnostics
  - error state
  - open report/GIA/GIL artifact actions

Design direction:

- The canvas is the center of gravity.
- The graph list and publish queue should support the canvas, not compete with it.
- Use compact, professional controls; avoid oversized hero marketing copy.
- The workspace should feel like a real editor, not a dashboard landing page.

## 8. Publish Job UX

Publish is an operational pipeline.

Statuses:

- queued
- validating
- compiled_ir
- running
- completed
- failed

Timeline labels:

- Queued
- Validate
- Export IR
- Run
- Complete

Required job details:

- graph id
- mode, usually `compile-inject`
- updated timestamp
- current status chip
- latest diagnostics
- error message if failed
- artifact actions:
  - Open Report
  - Open GIA
  - Open GIL

Design requirement:

- A failed job must be obvious but not visually destructive.
- A running job should show progress and make logs feel live.
- Completed artifacts should be easy to reveal.

## 9. Service And Data State UX

The UI must represent these states:

- service URL not injected yet
- connecting to local service
- online
- degraded / polling fallback
- empty graph list
- no selected graph
- graph document loading
- graph document failed to load
- clean draft
- dirty draft
- saving
- save conflict
- save error
- reloading latest server copy
- validation clean
- validation warnings/errors
- publish job queued/running/completed/failed
- tool route unavailable/planned

Empty states should be specific and actionable.

Bad:

- “No data”
- “Something went wrong”

Good:

- “Select a blueprint from the index to load the web workspace canvas.”
- “No publish jobs have been created yet. Launch compile and inject from the canvas or a graph row when ready.”
- “The server copy changed on disk. Reload the latest document, discard local edits, or retry save after reloading.”

## 10. Visual System

Use a dark, desktop-focused visual system.

Recommended palette:

- Deep page background: near-black navy, `#07111d` / `#040b14`
- Primary text: warm off-white, `#f4efe6`
- Secondary text: cool gray-blue, `#b5c2d8`
- Tertiary text: muted slate, `#7f90aa`
- Warm command accent: amber/orange, `#f4ac60`
- Cool graph accent: blue, `#79a8ff`
- Success: green, `#7bcea6`
- Danger: red-pink, `#ff8a93`

Do not make the whole UI one-color blue or purple. The warm/cool pairing is important:

- amber = action, command, active focus, publish
- blue = graph structure, information, service, server graphs
- green = success/completed
- red = failure/conflict/error

Typography:

- UI font: Aptos / Segoe UI Variable / Microsoft YaHei UI
- Display font feel: Bahnschrift or a condensed technical sans
- Use compact headings inside panels.
- Do not use hero-scale type except for the route title or startup screen.

Layout:

- Desktop-first grid.
- Stable dimensions for nav, topbar, inspector, canvas, tool deck, job cards.
- Avoid layout shift when status text changes.
- Avoid nested cards. Use panels, rows, dividers, strips, and tool surfaces.
- Keep border radius moderate; do not over-round controls.

Surfaces:

- Use translucent dark panels only where they frame real work.
- Use separators and density before adding decorative chrome.
- Avoid decorative bokeh/orb backgrounds as the main idea.
- Subtle grid/dot texture is allowed in canvas/editor contexts.

## 11. Interaction And Motion

Motion should be restrained and operational.

Use:

- route transition: slight fade/translate when switching `/tools` and `/workspace`
- focus jump: graph/node/edge selection glow or brief outline pulse
- publish progress: timeline step activation
- inspector update: quick crossfade or slide-in of context details
- toolbar hover: small elevation or border accent
- node catalog open/close: compact overlay slide/fade

Avoid:

- playful bounce
- long cinematic transitions
- decorative animation unrelated to state
- motion that makes dense editing feel slow

## 12. Accessibility And Ergonomics

Must support long desktop sessions:

- High contrast text.
- Clear focus-visible states.
- Hit targets around 36-44px minimum.
- Keyboard-friendly controls.
- Text must not overflow buttons or sidebars.
- Status must not rely on color alone; use labels and chips.
- Graph IDs and paths may be long; allow truncation with readable wrapping where needed.
- Inspector should scroll independently.
- Main workspace should scroll independently.

## 13. Copy Tone

Use concise product UI copy.

Tone:

- precise
- operational
- confident
- not marketing
- not cute

Good labels already used in the app:

- Workshop Dashboard
- Blueprint Editor
- Package Scope
- Control Rooms
- Tool Deck
- Live Deck
- Featured Route
- Blueprint Index
- Available Blueprints
- Shell Canvas
- Canvas Workspace
- Publish Queue
- Compile & Inject Jobs
- Blueprint Inspector
- Validation Notes
- Draft Recovery

Use these concepts in the generated UI.

## 14. Mock Data For Stitch

Use realistic mock data so the design feels alive.

Package:

- Current package: `Demo Package`
- Package id: `demo`
- Also include global/shared scope.

Modes:

- Template
- Placement
- Combat
- Management
- Project
- Packages
- Composite
- Graph Library
- Validation
- Todo

Resource summary:

- Templates: 24
- Instances: 18
- Blueprints: 42
- Player Templates: 6
- Player Classes: 4
- Skills: 31
- Items: 67
- Signals: 19
- UI Layouts: 8

Graphs:

- `demo_graph` / `Demo Blueprint` / server / package blueprint / `graphs/demo`
- `combat_route_main` / `Combat Route Main` / server / package blueprint / `graphs/combat`
- `client_interact_entry` / `Client Interaction Entry` / client / shared blueprint / `graphs/client`
- `ui_preview_mount` / `UI Preview Mount` / client / package blueprint / `graphs/ui`

Validation issues:

- warning: `One execution branch is still disconnected.`
- error: `Missing required input: target_entity.`
- info: `Composite node mapping can be simplified.`

Publish jobs:

- `combat_route_main` / compile-inject / running
- `demo_graph` / compile-inject / completed
- `client_interact_entry` / compile-inject / failed with one diagnostic

Tools:

- UI Preview / preview / embedded / ready
- UI Workbench / authoring / embedded / ready
- Collage Preview / preview / planned / notes only
- Effect Preview / preview / external / ready
- Local Simulation / runtime / native / ready

## 15. What Not To Do

Do not:

- Design a landing page.
- Hide the graph workspace behind a marketing hero.
- Present Python business logic as if it lives in the frontend.
- Suggest replacing all PyQt companion behavior unless explicitly scoped.
- Remove package/mode switching.
- Remove the right Inspector.
- Remove the publish queue.
- Remove validation issue visibility.
- Collapse everything into generic dashboard cards.
- Use a purple gradient SaaS look.
- Use giant cards inside cards.
- Make the graph canvas look like a static illustration only.
- Make unavailable/planned tools look broken; they are part of migration status.

## 16. Expected Stitch Output

Generate a cohesive frontend design with these screens/states:

1. Startup / waiting for local service endpoint.
2. `/tools` Workshop Dashboard with selected embedded UI Preview.
3. `/tools/:toolId` with Local Simulation selected, showing native command/notes state.
4. `/workspace` Blueprint Editor with graph canvas, graph list, publish queue, and graph Inspector.
5. `/workspace` with node selected, showing editable node properties in Inspector.
6. `/workspace` with validation issue selected and focus jump state.
7. Publish queue with running, completed, and failed jobs.

The generated design should be directly translatable into React components in the existing Electron shell:

- `ShellLayout`
- `NavigationRail`
- `TopStatusBar`
- `InspectorPane`
- `ToolHubPage`
- `ToolCard`
- `GraphWorkspacePage`
- `GraphWorkspaceCanvas`
- `GraphRow`
- `PublishJobCard`

Keep the data model compatible with the current API payload names and states.

## 17. Final One-Sentence Prompt

Design a desktop Electron shell for Miliastra Wonderland Workshop: a dark, dense, calm operational UI for graph editing, resource scope switching, tool decks, validation, and compile/inject publishing, with Python as the business source of truth, Electron as the shell, and PyQt companion behavior respected as a migration boundary.
