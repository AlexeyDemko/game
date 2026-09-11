"""Compatibility view of the production MeCultivate combat catalog.

Combat Lab deliberately owns no combat numbers.  Existing lab imports stay
stable while every definition comes from the production package.
"""

from heavenly_flow.core.mecultivate.definitions.combat_forms import *  # noqa: F401,F403
