# SwitchBot Curtain Track 4 (Bluetooth) for Home Assistant

[![Validate](https://github.com/3NJ0YER/ha-switchbot-curtain-track4/actions/workflows/validate.yml/badge.svg)](https://github.com/3NJ0YER/ha-switchbot-curtain-track4/actions/workflows/validate.yml)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://hacs.xyz/docs/faq/custom_repositories)

[Deutsch](#deutsch) · [English](#english)

---

## Deutsch

Custom-Integration für den **SwitchBot Curtain Track 4**: lokal über Bluetooth, **ohne SwitchBot-Hub** und ohne Cloud im Betrieb.

Die offizielle SwitchBot-Integration von Home Assistant unterstützt dieses Modell bisher nicht (Stand November 2026). Der Curtain Track 4 nimmt nur **verschlüsselte** Befehle an (gleiches Verfahren wie bei den SwitchBot-Schlössern). Diese Integration nutzt dafür die Bibliothek PySwitchbot, die in Home Assistant schon enthalten ist, und sendet die Befehle des Curtain 3.

> **Status: getestet mit einem einzigen Gerät** (ein Curtain Track 4, Home Assistant 2026.11, Steuerung über ESPHome-Bluetooth-Proxies). Protokoll und Befehle stammen aus einer laufenden Installation; Version 0.1.0 mit Config Flow ist durch automatische Tests abgedeckt. Andere Firmware-Versionen können sich anders verhalten. Rückmeldungen über Issues sind willkommen.

### Funktionen

- Bluetooth-Discovery: Home Assistant findet den Vorhang von selbst.
- Einrichtung in der Oberfläche (Config Flow), mehrere Vorhänge möglich.
- Schlüssel wahlweise **über das SwitchBot-Konto abrufen** (E-Mail + Passwort, einmalig) oder **selbst eingeben** (Schlüssel-ID + Schlüssel). Gespeichert werden nur Schlüssel-ID und Schlüssel, **nie das Passwort**.
- Erneute Anmeldung (Re-Auth), wenn der Vorhang den gespeicherten Schlüssel ablehnt; Schlüssel jederzeit über „Neu konfigurieren“ austauschbar.
- Entitäten pro Gerät:
  - `cover` – öffnen, schließen, stoppen, Position setzen; zeigt „öffnet/schließt“ an
  - `sensor` Akku (%)
  - `sensor` Signalstärke (RSSI, dBm)
- Optionen: **Laufrichtung umkehren** und **Endlagen-Toleranz** (Standard 2 %: der Vorhang gilt als geschlossen, wenn er höchstens 2 % vor der Endlage steht).

### Voraussetzungen

- Home Assistant **2026.10** oder neuer (entwickelt mit 2026.11).
- Ein Bluetooth-Adapter oder ein **ESPHome-Bluetooth-Proxy mit aktiven Verbindungen** in Reichweite des Vorhangs.
- Der Vorhang ist in der SwitchBot-App eingerichtet (nötig, um den Schlüssel zu erhalten).

### Installation über HACS

1. HACS öffnen → Menü (⋮) → **Benutzerdefinierte Repositories**.
2. `https://github.com/3NJ0YER/ha-switchbot-curtain-track4` eintragen, Typ **Integration**, hinzufügen.
3. „SwitchBot Curtain Track 4 (Bluetooth)“ herunterladen.
4. Home Assistant neu starten.

Manuell: Ordner `custom_components/switchbot_curtain_track4` nach `config/custom_components/` kopieren und neu starten.

### Einrichtung

1. Nach dem Neustart erscheint der Vorhang unter **Einstellungen → Geräte & Dienste** als „Entdeckt“. Alternativ: **Integration hinzufügen** → „SwitchBot Curtain Track 4“.
2. Wählen, wie der Schlüssel angegeben wird:
   - **SwitchBot-Konto:** E-Mail und Passwort des Kontos, in dem der Vorhang angelegt ist. Die Daten werden nur für diesen einen Abruf verwendet.
   - **Manuell:** Schlüssel-ID (2 Hex-Zeichen) und Schlüssel (32 Hex-Zeichen), z. B. wenn du ihn schon mit einem anderen Werkzeug ausgelesen hast.
3. Die Integration baut eine Verbindung auf und prüft den Schlüssel am Gerät. Danach ist der Vorhang eingerichtet.

Optionen (Laufrichtung, Endlagen-Toleranz): **Geräte & Dienste → SwitchBot Curtain Track 4 → Konfigurieren**.

Umstieg von einer eigenen YAML-Lösung: den alten `cover:`-Eintrag und den alten Ordner unter `custom_components` entfernen, neu starten, dann wie oben einrichten. Die Entitäts-ID ändert sich dabei; Automationen ggf. anpassen.

### Einschränkungen und Unsicherheiten

- **Getestet mit einem Gerät.** Firmware-Updates von SwitchBot können das Funkprotokoll ändern.
- **Modell-Erkennung:** Der Curtain Track 4 wird an den letzten vier Bytes seiner Service-Daten (UUID `FD3D`) erkannt: `00 10 C8 E0` (Produkt-ID `0x10C8E0`). Neuere SwitchBot-Produkte nutzen alle dieses Schema (z. B. Hub 3 = `00 10 B9 40`); PySwitchbot 3.15.1 kennt die ID des Curtain Track 4 nicht. Die Variante mit führendem `01` wird ebenfalls akzeptiert, wurde aber nicht beobachtet. Der Matcher in `manifest.json` grenzt nur auf SwitchBot-Geräte ein (Hersteller-ID 2409 + Service-Daten `FD3D`), die genaue Prüfung passiert im Config Flow.
- **Akku** wird aus Service-Daten-Byte 2 gelesen. Im Herstellerdaten-Byte 12 stand bei Tests derselbe Wert; welches Feld SwitchBot offiziell meint, ist nicht dokumentiert.
- **Re-Auth:** Ein falscher Schlüssel ist von einer schlechten Funkverbindung nicht sicher zu unterscheiden. Die Integration prüft den Schlüssel erst nach zwei unbestätigten Befehlen in Folge und startet die erneute Anmeldung nur, wenn das Gerät den Schlüssel dabei ausdrücklich ablehnt.
- Die Laufrichtung (öffnet/schließt) wird aus der Positionsänderung bzw. dem Fahrziel abgeleitet, das Gerät meldet sie nicht direkt.
- Keine Unterstützung für Lichtsensor, Kalibrierung, Geschwindigkeit oder gekoppelte Vorhänge.
- Die SwitchBot-Kontoanmeldung nutzt dieselbe inoffizielle Schnittstelle wie die offizielle HA-Integration für Schlösser; wenn SwitchBot sie ändert, bleibt die manuelle Eingabe.
- Sobald die offizielle SwitchBot-Integration das Modell unterstützt, sollte man dorthin wechseln.

Kein offizielles Produkt von SwitchBot / Wonderlabs. „SwitchBot“ ist eine Marke ihres Inhabers.

---

## English

Custom integration for the **SwitchBot Curtain Track 4**: local Bluetooth control, **no SwitchBot hub** and no cloud during operation.

Home Assistant's official SwitchBot integration does not support this model yet (as of November 2026). The Curtain Track 4 only accepts **encrypted** commands (same scheme as the SwitchBot locks). This integration uses PySwitchbot, which already ships with Home Assistant, and sends Curtain 3 commands.

> **Status: tested with a single device** (one Curtain Track 4, Home Assistant 2026.11, ESPHome Bluetooth proxies). Protocol and commands come from a working installation; version 0.1.0 with the config flow is covered by automated tests. Other firmware versions may behave differently. Feedback via issues is welcome.

### Features

- Bluetooth discovery.
- UI setup (config flow), multiple curtains supported.
- Encryption key either **retrieved from your SwitchBot account** (email + password, once) or **entered manually** (key ID + key). Only key ID and key are stored, **never the password**.
- Re-authentication when the curtain rejects the stored key; the key can be replaced at any time via "Reconfigure".
- Entities per device:
  - `cover` – open, close, stop, set position; reports opening/closing
  - `sensor` battery (%)
  - `sensor` signal strength (RSSI, dBm)
- Options: **reverse direction** and **end position tolerance** (default 2 %: the curtain counts as closed when it is within 2 % of the closed end).

### Requirements

- Home Assistant **2026.10** or newer (developed on 2026.11).
- A Bluetooth adapter or an **ESPHome Bluetooth proxy with active connections** in range of the curtain.
- The curtain is set up in the SwitchBot app (needed to obtain the key).

### Installation via HACS

1. Open HACS → menu (⋮) → **Custom repositories**.
2. Add `https://github.com/3NJ0YER/ha-switchbot-curtain-track4`, type **Integration**.
3. Download "SwitchBot Curtain Track 4 (Bluetooth)".
4. Restart Home Assistant.

Manual: copy `custom_components/switchbot_curtain_track4` to `config/custom_components/` and restart.

### Setup

1. After the restart the curtain shows up as "Discovered" under **Settings → Devices & services**. Or: **Add integration** → "SwitchBot Curtain Track 4".
2. Choose how to provide the key:
   - **SwitchBot account:** email and password of the account the curtain belongs to. They are only used for this one request.
   - **Manual:** key ID (2 hex characters) and key (32 hex characters).
3. The integration connects and checks the key on the device, then creates the entry.

Options (direction, end tolerance): **Devices & services → SwitchBot Curtain Track 4 → Configure**.

### Limitations and open questions

- **Tested with one device.** SwitchBot firmware updates may change the protocol.
- **Model detection:** the Curtain Track 4 is recognised by the last four bytes of its `FD3D` service data: `00 10 C8 E0` (product id `0x10C8E0`). Newer SwitchBot products all use this scheme (e.g. Hub 3 = `00 10 B9 40`); PySwitchbot 3.15.1 does not know the Curtain Track 4 id. A leading `01` is accepted too but was not observed. The `manifest.json` matcher only narrows discovery to SwitchBot devices (manufacturer id 2409 + `FD3D` service data); the exact check happens in the config flow.
- **Battery** is read from service data byte 2. Manufacturer data byte 12 carried the same value in tests; which one is authoritative is undocumented.
- **Re-auth:** a wrong key cannot be told apart reliably from a bad radio link. The key is only checked after two unconfirmed commands in a row, and re-auth starts only if the device explicitly rejects it.
- Opening/closing is derived from position changes and the target position; the device does not report it directly.
- No support for light sensor, calibration, speed or paired curtains.
- Account login uses the same unofficial endpoint as the official HA integration for locks; if SwitchBot changes it, manual entry still works.
- Once the official SwitchBot integration supports this model, prefer that one.

Not affiliated with SwitchBot / Wonderlabs. "SwitchBot" is a trademark of its owner.

### Protocol notes

| Source | Byte | Meaning |
| --- | --- | --- |
| Manufacturer data, id 2409 | 0–5 | device MAC |
| | 8 (bits 0–6) | position, 0 = open, 100 = closed |
| | 8 (bit 7) | moving |
| Service data `FD3D` | 2 (bits 0–6) | battery % |
| | last 4 | product id `00 10 C8 E0` |

Commands (encrypted, PySwitchbot `SwitchbotEncryptedDevice`): move `570f450105ff<pos>`, stop `570f450001`; success when response byte 0 is `01`.

### Development

```bash
pip install -r requirements_test.txt
pytest
```

The GitHub workflow runs hassfest, HACS validation and the tests. Tests need Linux or macOS (Home Assistant's test harness does not run on Windows).

## License

MIT, see [LICENSE](LICENSE).
