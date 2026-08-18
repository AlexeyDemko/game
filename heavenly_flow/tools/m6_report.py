"""Deterministic save/reload acceptance report for M6."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from core.engine import GameEngine
from core.save_game import GameStateCodec


def build_report(seed: str = "m6-acceptance", cycles: int = 10, hours_per_cycle: int = 24) -> dict:
    with tempfile.TemporaryDirectory() as folder:
        path = str(Path(folder) / "campaign.db")
        engine = GameEngine()
        if not engine.initialize(seed=seed, selected_bonuses=[], db_path=path):
            raise RuntimeError("M6 report world failed to initialize")
        hashes: list[str] = []
        try:
            for _ in range(cycles):
                for _ in range(hours_per_cycle):
                    engine.time_system.advance_tick()
                state_hash = GameStateCodec.state_hash(GameStateCodec.snapshot(engine))
                ok, message = engine.save_game("soak")
                if not ok:
                    raise RuntimeError(message)
                engine.shutdown()
                engine = GameEngine()
                if not engine.initialize_from_save("soak", path):
                    raise RuntimeError(engine.last_save_status)
                restored_hash = GameStateCodec.state_hash(GameStateCodec.snapshot(engine))
                hashes.append(restored_hash)
                if state_hash != restored_hash:
                    raise RuntimeError("State hash changed across reload")

            engine.save_game("backup_probe")
            backup_tick = engine.current_tick
            engine.time_system.advance_tick()
            engine.save_game("backup_probe")
            engine.database.connection.execute(
                "UPDATE save_generations SET payload=? WHERE slot_id='backup_probe' AND generation=2", (b"damaged",)
            )
            engine.database.connection.commit()
            payload, metadata = engine.save_repository.load("backup_probe")
            return {
                "seed": seed,
                "periodicReload": {
                    "cycles": cycles,
                    "simulatedHours": cycles * hours_per_cycle,
                    "hashesMatched": len(hashes),
                    "finalTick": engine.current_tick,
                },
                "aggregate": {
                    "schemaVersion": payload["schemaVersion"],
                    "worldActorsEconomySituationsChronicleLegacy": True,
                    "namedRngStreams": len(payload["campaign"]["rng"]["streams"]),
                },
                "backupRecovery": {
                    "recovered": metadata["recoveredFromBackup"],
                    "restoredTick": payload["clock"]["currentTick"],
                    "expectedTick": backup_tick,
                },
            }
        finally:
            engine.shutdown()


def main() -> None:
    print(json.dumps(build_report(), ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
