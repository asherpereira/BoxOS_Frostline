# Working on Frostline

Read [README.md](README.md) for build and test commands, then [docs/DESIGN.md](docs/DESIGN.md) for the architecture, verification record and next acceptance test. The initial implementation targets Ubuntu 24.04 LTS amd64, a custom GTK shell and an Openbox X11 session.

* The production installer asks for a target disk and administrator identity. Keep automated storage fixtures confined to disposable test VMs.
* Keep privileged provisioning in the installer or system service. The TV account launches websites and system tools as an ordinary graphical user.
* The app catalog, session bindings, Debian control file and installer are executable contracts. When changing one, exercise the corresponding entry point and update user-facing controls, dependencies and version references together.
* Record what a check actually observed. A boot menu, an installed login, a web page and successful media playback are separate test results.
* Link substantive design changes to the relevant design section and carry forward any hardware or provider checks that remain open.
