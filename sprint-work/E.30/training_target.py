"""Use the Foundation provisioning procedure with the E.30 learner app identity."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'E.29'))
from training_target import main


if __name__ == '__main__':
    main(schema='E30_LEARNER', app=830016)
