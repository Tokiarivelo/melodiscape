# Test on a phone, a headset and a gamepad

The cloud agents have no graphics card, phone, headset or gamepad: only this test tells whether the world is smooth on real hardware. It takes five minutes.

## 1. Open the version to test

| Way | What to do |
|---|---|
| **The computer that holds the code** (tests a branch before it is merged) | Get the branch, then `make install` once and `make phone`. It makes a fast build, starts the API and prints the addresses to open, such as `http://192.168.1.20:3000/play/demo?template=00000000-0000-7000-8000-000000000004`. Phone and computer on the same Wi-Fi |
| **The public site** (only what is merged and deployed) | `https://melodiscape.cloud/play/demo?template=00000000-0000-7000-8000-000000000004` |

- Do not judge speed on `make dev-web` or `pnpm dev`: the development server is slower than the real page.
- The page does not open: allow port 3000 in the computer's firewall; some guest Wi-Fi networks forbid machines to talk to each other (share the phone's connection instead).

An Android phone on a USB cable, with USB debugging allowed: `node apps/web/scripts/phone-check.mjs` does all of § 3 by itself in three worlds and prints the reports.
The duels have their own measure (spec 20, phase A): `node apps/web/scripts/duel-check.mjs` opens `/duel`, plays three minutes and says whether 60 pictures a second hold; it prints the heat, and only counts on a phone that starts cold.
The duel on line (spec 20, phase C): `node apps/web/scripts/duel-line-check.mjs` makes this computer and the phone fight each other on a line made worse on purpose (100 ms, 2 % lost) and counts the corrections; `--two` does it with two pages and no phone. When it says that there is no way between them, the Wi-Fi keeps its devices apart: a relay is needed, or the phone's connection shared by USB.
The phone may go on sharing its connection by USB: `adb` works beside it, no file transfer needed. When `adb devices` says `no permissions`, Linux lacks the rule for the maker of the phone (`lsusb` gives its number, `1bbb` for TCL); once, then accept on the phone:

```bash
echo 'SUBSYSTEM=="usb", ATTR{idVendor}=="1bbb", MODE="0660", GROUP="plugdev"' | sudo tee -a /etc/udev/rules.d/51-android-usb.rules
sudo udevadm control --reload-rules && sudo udevadm trigger --action=change --subsystem-match=usb --attr-match=idVendor=1bbb
```

## 2. Before the test

1. Take the phone off battery saver, close the other apps, let it cool down.
2. Use an up-to-date Chrome (Android) or Safari (iPhone).
3. In Chrome, open `chrome://gpu`: "WebGL: Hardware accelerated" must be there. "Software only" explains a very slow world on its own.

## 3. The measure (30 seconds)

1. Open the address and wait for the world. Press **Play** so the song runs.
2. Open the **View** panel, then press **Test the smoothness (30 s)**. The page explores, walks and rides for ten seconds each: touch nothing.
3. Read the verdict of each view:

| Verdict | Pictures a second | Meaning |
|---|---|---|
| Smooth | 50 or more | nothing to do |
| Not quite smooth | 30 to 49 | playable |
| Slow | under 30 | to be cured: send the report |

4. Press **Copy the result** and send the text with the name of the phone. On an `http://` address the browser refuses the copy: the text appears in the card, select it or take a screenshot.

Do it in three worlds, by the end of the address or by the picker of worlds in the player:

| World | End of the address |
|---|---|
| Living City, the world of the demo, a heavy town | `/play/demo` |
| Sunlit Village | `/play/demo?template=00000000-0000-7000-8000-000000000008` |

The first line of the report names the world that was really shown. `living-city` after asking for the village: the server of the worlds did not answer.

A second run after five minutes of play shows whether the phone slows down when it is hot.

## 4. What the report says

```text
Melodiscape fluidity | world living-city | page 390x844 @2.75 | low (auto) | song playing
GPU Adreno (TM) 619 | taken for: handheld weak
walk: 41 fps, slowest 62 ms, 880k triangles, 134 calls, sharpness 1.5
```

(An example of the form, not a measure.)

- `low` / `high`: the quality in use, `(auto)` when the page picked it, `(chosen)` when you did in the account menu (3D quality: Auto, Light, High). `?quality=high` or `?quality=low` at the end of the
  address forces one for this page. If `low` is smooth, try High and send that report too.
- `taken for`: what the page thinks of the device (`handheld strong`...). If it is wrong, say so: it is one line to correct in `xr/device-grade.ts`.
- `sharpness`: pixels drawn for one pixel of the page. It goes down when the phone cannot follow and up again when it can. Slow **and** a low sharpness: the pixels are not the cause, look at triangles and calls.
- `slowest`: the slowest picture in a hundred. High with a good average: jerks, not slowness.

## 5. What to look at by hand

- [ ] The world is sharp: grass, bricks and signs near the eye, no stairs on the edges of roofs.
- [ ] Nothing appears or vanishes at the edge of the screen when turning quickly.
- [ ] Drive a car, a boat and a plane with the thumbs: speed, height, place of the buttons, nothing under a finger.
- [ ] Take a vehicle, **then** press Play: it stays in your hands. Let it go: it flies back to its route without a leap.

## 6. Headset

1. Open the address in the headset's browser. **VR needs `https://`**: the public site, or `make dev` with its certificate accepted. Over `http://` the page works but VR does not.
2. Press **Enter VR**, stay two minutes in `living-city`, turn the head quickly, seek in the song.
3. Note judder, objects doubled in one eye, text too small, any discomfort. The full list is in the `xr-verify` skill.

## 7. Gamepad

1. Pair the gamepad with the phone or computer, open the page and press any button: browsers hide a gamepad until then.
2. In **Ride**, take the controls. The help of the page shows the buttons of the vehicle.
3. Note a wrong button, a reversed axis, a stick that drifts by itself.
