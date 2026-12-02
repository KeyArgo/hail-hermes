# Status menu: the quick half of Hail Hermes

Owner: *"think of everything a user will need to do quickly — maybe pairing, checking the status of
every part of it, maybe switching the character. We can try putting everything else in Hail Hermes on
the left. and see if we need to move anything back."*

So: the popover carries what is **quick**, the left-rail page carries what is **deep**, and anything
that turns out to be needed quickly lives in both.

## The rule

The popover answers four questions without leaving it:

1. **Are all the parts alive?** Hub · Desktop · Watch · Voice, as state chips.
2. **Can I talk right now?** One primary control.
3. **Is anything waiting on me?** Pairing, at the top when it exists.
4. **Can I change the two things people change most?** Character and answer quality.

Everything else — sessions, voice tuning, speech rate, device revocation, model catalogue, toolsets —
is a tab away in the page, reached from the footer.

## Layout

```
 Hail Hermes                              v1.0.0  ×
 Hub running · Desktop connected · Watch offline · Voice ready

 [ Hold to talk ]                     ← or "Start the hub" when it is down
 [ Ask a quick question… ]  [Send]    ← disabled and relabelled when the hub is down

 PAIRING                              ← only while a request is waiting
 Watch shows 428 913        [Approve] [Deny]

 CHARACTER                     Hermes ← the selected name, always spelled out
 ( ) ( ) ( ) ( ) ( ) ( )  +2          ← the eight looks, current one ringed

 MODEL                           Fast
 Answer quality             [Fast | Smarter]

 NOW
 Hail-Hermes · 3 min ago       Continue →

 DEVICES
 This desktop · connected
 WearOS Watch · offline · 2 days
 Manage paired devices →

 Open full pane →                Settings
```

## Decisions worth stating

- **One grammar for the chips: `Part: state`.** Hub *running*, Desktop *connected*, Watch *offline*,
  Voice *ready*. The first draft mixed "Hub 8767", "Desktop connected" and "Voice ready", which reads
  as three different things.
- **The character row names its selection.** A strip of eight circles is a colour picker unless the
  heading says "Character · Hermes". It shows every look in both states, so the row does not move
  around as things connect.
- **Nothing is hidden that explains the state.** When the hub is stopped, the chat field stays in
  place but is disabled and says *"Start the hub to talk"* — an enabled box that cannot send is worse
  than no box.
- **Pairing can exist while the watch shows offline.** That is not a contradiction: a watch pairing
  for the first time is not yet a paired, connected device. The chip row reports the link, the pairing
  row reports the request.
- **Voice state is honest.** *ready* once the speaker test passes, *idle* when nothing is loaded, and
  a warning tone if the last attempt failed — never a dash.
- **Two rows per list, then a link.** "Manage paired devices →" opens the page's device list, which is
  where revocation belongs.

## What moves to the page (left rail)

Already there and staying: Sessions (full list, rename, slots), Character (all looks *and* the six
personas), Settings (voice, rate, model catalogue, toolsets, hub port, LAN access), Devices (revoke),
Demo button.

Removed from the popover in this design: the embedded settings screen, the duplicate pending list, the
"Mode: Quick ask" line, and the version-only chip row.

## What to watch after it ships

The rule says "move things back if they are needed quickly". The candidates for a return visit, in
likelihood order: **speaking rate** (people adjust it more than once), **persona** (easy to confuse
with Character), and **hub port** (only if someone runs two hubs). Each of those is one row away
without changing the shape, so the menu can grow by a row or two and stay a lite version.
