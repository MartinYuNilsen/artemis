<!-- platforms: tvos; apps: no.tv2.sumo.qa, no.tv2.sumo.dev -->
## TV 2 Play (Apple TV) - verified facts

The UI is Norwegian. Labels below are exact.

**Navigation**
- Top tab bar, left to right: profile tab (its label is "Logg inn" when logged out), search (icon only, no text), Hjem, Sport, an event tab (currently "Håndball-EM"; earlier "VM26" as a logo with no text; it changes with the season), Film, Serier, Nyheter, Direkte TV, Disney+ (rightmost; the bar scrolls to show the last tabs).
- After launch, focus is ALREADY on the Hjem tab in the tab bar. Do not press DPAD_UP first; start moving with DPAD_RIGHT. To reach Film from Hjem, press DPAD_RIGHT past Sport and the event tab, one press per observation.
- A tab's page can show an error such as "Kan ikke koble til TV 2 Play" with a "Prøv igjen" button (the event tab often does). That is the page's own problem: keep moving along the tab bar and ignore it.
- A tab's page loads when the tab takes focus. Do NOT press ENTER on a tab. The page renders a moment later: observe before the next key.
- From the tab bar, DPAD_DOWN enters the page, but it does NOT land on the first tile (it lands mid-row). DPAD_LEFT/RIGHT move along the row.
- One key per observation. Never chain ENTER straight after a navigation key; the screen may not be ready and the ENTER is lost.

**Launch and dialogs**
- A fresh launch shows a blank dark-purple screen for 4-7 s before Hjem appears with focus.
- A logged-in app first shows the profile chooser. Its heading is "Hvem ser på?" or the family name (e.g. "Familien QA"); it always has "Husk valget mitt på denne enheten". Press ENTER on the focused profile.
- "Vil du ha de beste serietipsene?" is a marketing dialog: choose "Ikke nå". Never accept it.
- After a login, "Visste du at du har Disney+ inkludert?" appears with two buttons: choose "Kanskje senere". Never choose "Kom i gang med Disney+". Dialogs like these can appear one after another; decline each, then continue.
- Rule for any dialog that offers something (activate, subscribe, get started, allow): decline or choose the "later" option, unless the task says otherwise.

**Screens**
- Title details page: "Trailer", "Logg inn" (when logged out), "Medvirkende" (cast; names contain non-breaking spaces), "Se også" (related titles). Do not press play.
- Search: from Hjem press DPAD_LEFT once to the search tab (the page opens on focus), DPAD_DOWN to the on-screen keyboard (Norwegian layout, submit key "ferdig"), then input_text(clear_exist=false). Results ("Søkeresultat (N)") appear without ENTER. From the keyboard, the first DPAD_DOWN lands on a filter chip ("Serier", "Film"), the next on the first result tile.
- input_text puts the WHOLE query into the search field at once. Results (or the empty state "Vi fant ingenting") appear immediately, without ENTER. Never type the query again key by key with the D-pad on the on-screen keyboard; read the results instead.
- Looking for a SPECIFIC title (one named in the task): use Search, even if the task mentions a tab or row where it might be. Do not scroll the Serier or Film rows looking for it: that takes dozens of presses and the rows change daily.
- When ANY title will do (for example "open a movie and check its details page"): do not search. Take one from the page you are on: Hjem, or the Film/Serier tab, DPAD_DOWN into the first row and open the focused tile.
- Title page: focus lands on the play button (e.g. "Spill av S1E1" or "Se den nå"). NEVER press it. One DPAD_DOWN reaches the list button: "Legg i min liste" (not in the list) or "Lagt til" (in the list). ENTER toggles it at once; there is no confirmation.
- Min liste lives on the user page (the profile tab, leftmost: from Hjem press DPAD_LEFT twice; the page opens on focus). DPAD_DOWN goes first to "Bytt bruker", then "Fortsett å se", then the Min liste rows: "Mine serier og programmer" (series) and "Mine filmer" (films).
- The Min liste rows ("Mine serier og programmer", "Mine filmer") show no title text under the tiles on screen, but the element list names each tile (e.g. "Bakeskolen" right below the "Mine serier og programmer" heading). A title in BOTH "Fortsett å se" and Min liste appears twice in the element list: one entry under each heading. Judge by which heading the entry sits under (its y position).
- Search's "Tidligere søk" (recent searches) lists the titles you OPENED from search results, as tiles with an "X" to remove them; it does not list the typed query text.
- On the QA app, VOD plays a test-pattern video ("NTSC SQUARE 1920 x 1080 ...", about 30 min) instead of the real programme; that is expected, not an error.
- The Min liste rows are stale after a change: an added or removed title shows up only after the app is relaunched and the profile chosen again. Relaunch before you check the list.
- Profiles and family: the account is a family ("Familien QA") that can hold several profiles, including kids profiles. Having only one profile ("Test") on the chooser today does NOT mean kids profiles or the kids section don't exist; it only means none has been added yet.
- Adding a family member: on the profile chooser (profile tab, "Bytt bruker"), press "Legg til" -> "Navn på familiemedlem" (type a first name in the Fornavn field, submit with "ferdig") -> "over 13?" -> answer "Nei" for a child -> "Tilpass innhold", where the age group is chosen (e.g. the toggle "Kun innhold for de minste? (0-6)"; read the other age options on screen) -> "Neste" -> "Velg din avatar". Pressing "Velg" there CREATES the profile. Only press it when the task explicitly says to create a profile.
- The age split: "Først, er <navn> over 13 år?" "Ja" = an adult member (sends an invitation; never in tests), "Nei" = a kids profile (under 13). "Tilpass innhold" then has one toggle, "Kun innhold for de minste? (0-6)", default "Nei"; ENTER flips it.
- Typing a name: the Fornavn field shows only its placeholder until the keyboard is open. ENTER on the field opens the keyboard, then input_text, then DPAD_DOWN (past the letter, number and mode rows) to "ferdig"/"done" and ENTER.
- "Rediger" on the chooser (or Innstillinger -> Konto -> Familie -> Rediger) lists the profiles with a pencil; the owner's ("Test") editor has only a name field, "Avbryt" and "Lagre".
- Settings: profile tab, DPAD_DOWN, "Innstillinger" -> Konto, Om appen, Vilkår og personvern, Trenger du hjelp?, and "Logg ut" (bottom right).
- Some labels exist twice: "Logg inn" is both the profile tab and the button on its page; "Logg ut" appears on two screens. Act on the one that has focus.

**Player**
- While a video loads, "Det oppstod en feil, vi prøver på nytt..." can show briefly; wait, playback usually starts by itself.
- DPAD_UP shows the transport controls: title, timeline, and the subtitle and audio buttons (subtitles are "Av" by default). DPAD_DOWN instead opens a panel with the tabs "Info" and "Episoder"; it has no subtitle setting.
- With the timeline focused, DPAD_RIGHT/LEFT skips. BACK first hides the controls; a second BACK leaves the player.

**Never do**
- Never press: "Send SMS", "Opprett", "Lagre", "Velg", "Kom i gang!", or any purchase or subscription button.
- When adding a family member, never answer "Ja" to "over 13" (it creates a pending invitation); stop before the avatar screen's "Velg".
- Never change parental control, payment or subscription settings, and never rename or delete a profile.

**Content**
- Catalog titles, rows and hero banners change from day to day. Never rely on a particular title being first or present; read what is on screen.
