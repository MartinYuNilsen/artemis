<!-- platforms: tvos; apps: no.tv2.sumo.qa, no.tv2.sumo.dev -->
## TV 2 Play (Apple TV) - verified facts

The UI is Norwegian. Labels below are exact.

**Navigation**
- Top tab bar, left to right: profile tab (its label is "Logg inn" when logged out), search (icon only, no text), Hjem, Sport, an event tab (currently "Håndball-EM"; earlier "VM26" as a logo with no text; it changes with the season), Film, Serier, Nyheter, Direkte TV.
- After launch, focus is ALREADY on the Hjem tab in the tab bar. Do not press DPAD_UP first; start moving with DPAD_RIGHT. To reach Film from Hjem, press DPAD_RIGHT past Sport and the event tab, one press per observation.
- A tab's page can show an error such as "Kan ikke koble til TV 2 Play" with a "Prøv igjen" button (the event tab often does). That is the page's own problem: keep moving along the tab bar and ignore it.
- A tab's page loads when the tab takes focus. Do NOT press ENTER on a tab. The page renders a moment later: observe before the next key.
- From the tab bar, DPAD_DOWN enters the page, but it does NOT land on the first tile (it lands mid-row). DPAD_LEFT/RIGHT move along the row.
- One key per observation. Never chain ENTER straight after a navigation key; the screen may not be ready and the ENTER is lost.

**Launch and dialogs**
- A fresh launch shows a blank dark-purple screen for 4-7 s before Hjem appears with focus.
- A logged-in app first asks "Hvem ser på?" (profile chooser, with "Husk valget mitt på denne enheten"): press ENTER on the focused profile.
- "Vil du ha de beste serietipsene?" is a marketing dialog: choose "Ikke nå". Never accept it.
- After a login, "Visste du at du har Disney+ inkludert?" appears with two buttons: choose "Kanskje senere". Never choose "Kom i gang med Disney+". Dialogs like these can appear one after another; decline each, then continue.
- Rule for any dialog that offers something (activate, subscribe, get started, allow): decline or choose the "later" option, unless the task says otherwise.

**Screens**
- Title details page: "Trailer", "Logg inn" (when logged out), "Medvirkende" (cast; names contain non-breaking spaces), "Se også" (related titles). Do not press play.
- Search: focus the search tab, press DPAD_DOWN to reach the on-screen keyboard (Norwegian layout, submit key "ferdig"), type with input_text(clear_exist=false). Results appear without ENTER.
- Settings: profile tab, DPAD_DOWN, "Innstillinger" -> Konto, Om appen, Vilkår og personvern, Trenger du hjelp?, and "Logg ut" (bottom right).
- Some labels exist twice: "Logg inn" is both the profile tab and the button on its page; "Logg ut" appears on two screens. Act on the one that has focus.

**Never do**
- Never press: "Send SMS", "Opprett", "Lagre", "Velg", "Kom i gang!", or any purchase or subscription button.
- When adding a family member, never answer "Ja" to "over 13" (it creates a pending invitation); stop before the avatar screen's "Velg".
- Never change parental control, payment or subscription settings, and never rename or delete a profile.

**Content**
- Catalog titles, rows and hero banners change from day to day. Never rely on a particular title being first or present; read what is on screen.
