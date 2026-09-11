import QtQuick
import QtMultimedia

// Низколатентные одноразовые WAV. Пары одинаковых эффектов дают простую
// полифонию и не обрывают предыдущий удар при серии касаний.
Item {
    id: bank
    width: 0
    height: 0
    visible: false

    property real masterVolume: 0.20
    property real lastHitAt: 0
    property int lightWhooshCursor: 0
    property int heavyWhooshCursor: 0
    property int lightHitCursor: 0
    property int heavyHitCursor: 0
    property int blockCursor: 0

    readonly property string audioRoot: "../../../assets/mecultivate/combat/audio/prototype/"
    onMasterVolumeChanged: {
        if (masterVolume <= 0) {
            var sounds = [whooshLightOne, whooshLightTwo, whooshHeavyOne, whooshHeavyTwo,
                          hitLightOne, hitLightTwo, hitHeavyOne, hitHeavyTwo,
                          blockOne, blockTwo, stepSound, fallSound, breathSound, qiSound, bloodSound, bellSound]
            for (var i = 0; i < sounds.length; i++) sounds[i].stop()
        }
    }

    SoundEffect { id: whooshLightOne; source: bank.audioRoot + "whoosh_light_1.wav"; volume: bank.masterVolume * 0.30 }
    SoundEffect { id: whooshLightTwo; source: bank.audioRoot + "whoosh_light_2.wav"; volume: bank.masterVolume * 0.30 }
    SoundEffect { id: whooshHeavyOne; source: bank.audioRoot + "whoosh_heavy_1.wav"; volume: bank.masterVolume * 0.38 }
    SoundEffect { id: whooshHeavyTwo; source: bank.audioRoot + "whoosh_heavy_2.wav"; volume: bank.masterVolume * 0.38 }
    SoundEffect { id: hitLightOne; source: bank.audioRoot + "hit_light_1.wav"; volume: bank.masterVolume * 0.48 }
    SoundEffect { id: hitLightTwo; source: bank.audioRoot + "hit_light_2.wav"; volume: bank.masterVolume * 0.48 }
    SoundEffect { id: hitHeavyOne; source: bank.audioRoot + "hit_heavy_1.wav"; volume: bank.masterVolume * 0.58 }
    SoundEffect { id: hitHeavyTwo; source: bank.audioRoot + "hit_heavy_2.wav"; volume: bank.masterVolume * 0.58 }
    SoundEffect { id: blockOne; source: bank.audioRoot + "block_1.wav"; volume: bank.masterVolume * 0.43 }
    SoundEffect { id: blockTwo; source: bank.audioRoot + "block_2.wav"; volume: bank.masterVolume * 0.43 }
    SoundEffect { id: stepSound; source: bank.audioRoot + "step.wav"; volume: bank.masterVolume * 0.20 }
    SoundEffect { id: fallSound; source: bank.audioRoot + "fall.wav"; volume: bank.masterVolume * 0.56 }
    SoundEffect { id: breathSound; source: bank.audioRoot + "breath.wav"; volume: bank.masterVolume * 0.24 }
    SoundEffect { id: qiSound; source: bank.audioRoot + "qi.wav"; volume: bank.masterVolume * 0.25 }
    SoundEffect { id: bloodSound; source: bank.audioRoot + "blood.wav"; volume: bank.masterVolume * 0.28 }
    SoundEffect { id: bellSound; source: bank.audioRoot + "bell.wav"; volume: bank.masterVolume * 0.36 }

    function heavy(moveId) {
        return moveId === "mountain_fall"
                || moveId === "empty_gate"
                || moveId === "crimson_verdict"
    }

    function playMove(event) {
        var moveId = event.moveId || ""
        // Preparation is silent; block contact and evasive step have their own cues.
        if (moveId === "block" || moveId === "dodge") return
        if (moveId === "catch_breath") {
            breathSound.play()
            return
        }
        if (moveId === "iron_palm" || moveId === "boiling_step") stepSound.play()
        if (moveId === "still_barrier" || moveId === "stone_root" || moveId === "spirit_bell") {
            qiSound.play()
            return
        }
        if (bank.heavy(moveId)) {
            if (bank.heavyWhooshCursor++ % 2 === 0) {
                whooshHeavyOne.play()
            } else {
                whooshHeavyTwo.play()
            }
        } else if (bank.lightWhooshCursor++ % 2 === 0) {
            whooshLightOne.play()
        } else {
            whooshLightTwo.play()
        }
        if (["five_step_wind", "empty_gate"].indexOf(moveId) >= 0) {
            qiSound.play()
        }
        if (["red_claw", "boiling_step", "blood_lash", "crimson_verdict"].indexOf(moveId) >= 0) {
            bloodSound.play()
        }
    }

    function playHit(event) {
        var now = Date.now()
        if (now - bank.lastHitAt < 95) return
        bank.lastHitAt = now
        if (bank.heavy(event.moveId || "")) {
            if (bank.heavyHitCursor++ % 2 === 0) {
                hitHeavyOne.play()
            } else {
                hitHeavyTwo.play()
            }
        } else if (bank.lightHitCursor++ % 2 === 0) {
            hitLightOne.play()
        } else {
            hitLightTwo.play()
        }
    }

    function handle(event) {
        if (bank.masterVolume <= 0) return
        if (event.type === "counter_start") {
            bellSound.play()
        } else if (event.type === "move_start") {
            bank.playMove(event)
        } else if (event.type === "hit") {
            if (event.moveId !== "spirit_bell") bank.playHit(event)
        } else if (event.type === "dodge") {
            stepSound.play()
        } else if (event.type === "block" || event.type === "guard" || event.type === "guard_break") {
            if (bank.blockCursor++ % 2 === 0) {
                blockOne.play()
            } else {
                blockTwo.play()
            }
        } else if (event.type === "down") {
            fallSound.play()
        } else if (event.type === "winded") {
            breathSound.play()
        }
    }

    function stopPreview() { bellSound.stop() }

    function preview(kind) {
        if (bank.masterVolume <= 0) return
        bellSound.stop()
        if (kind === "bell") bellSound.play()
        else if (kind === "shield") qiSound.play()
        else if (["fist", "triple_fist", "mountain", "verdict"].indexOf(kind) >= 0) whooshHeavyOne.play()
        else if (["claw", "blood_dash", "blood_lash"].indexOf(kind) >= 0) bloodSound.play()
        else if (kind === "binding" || kind === "gate") qiSound.play()
        else if (kind === "lightning") bloodSound.play()
        else whooshLightOne.play()
    }

    function previewHit(kind) {
        if (bank.masterVolume <= 0) return
        // One quiet sustained strike, not three loud metal hits over the wave train.
        if (kind === "bell_wave") return
        if (kind === "shield") blockOne.play()
        else bank.playHit({moveId: ["fist", "mountain", "verdict"].indexOf(kind) >= 0 ? "mountain_fall" : "jade_needle"})
    }
}
