from domain.detours_api import router as detours
from domain.entrances_api import router as entrances
from domain.map_notes_api import router as map_notes
from domain.waiver_api import router as waivers
from domain.walk_profiles_api import router as walk_profiles

routers = (entrances, walk_profiles, detours, map_notes, waivers,)
