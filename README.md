# Foundation partner — E.30 training receiver

Hello/World APEX training receiver for [E.30](https://github.com/rstyczynski/APEX_CICD/tree/main/progress/E.30), using the 1.1.4 baseline from E.29.

The native source derives from APEX_CICD apex/f810001 and db/changes, with isolated application/schema identities, original E1 delivery gating removed, and an explicit compatible Foundation consumer bridge. The application still composes Hello/World configuration and persists immutable Greeting history. This Elaboration lab is not a production-ready migration product. Component contract versions and whole-application artifact versions are distinct.

For this E.30 training receiver, use SQLcl 25.4.2.0 build 25.4.2.37.1654, Java 21 and Oracle APEX 24.2. The SQLcl binary comes from Oracle SQL Developer for VS Code 25.4.1. The installer in `sprint-work/E.30/install-sqlcl.sh` extracts and verifies the same build for local use and the receiving workflow. Native metadata pins that client. Export, stage, verify, release, ZIP packaging and deployment remain SQLcl PROJECT operations. Use slashless native staging branches because the qualified client has a known slash-path comparison limitation. Never edit sqlcl.version to suppress a mismatch. GitHub Actions verifies the actual proposed merge candidate with native PROJECT; database/application experiments are separately retained in the progress repository.

E.28 handoff: Foundation 1.x main 0dc0cacedfc8e866f3137202046385497d8f244b; Foundation 2.x main 9971d53829dc527239db8087344ea24dde02a0cc. This increment continues that receiving-PR teaching story with the real application, rather than relabeling the E.28 plain SQL simulation as an APEX deployment.

No credentials or saved connections belong in this repository. Supply temporary connection/mapping inputs from the host or declared GitHub configuration; do not retain them in checkout scratch. Public native source contains synthetic training data only.
