# BlinkTalk

A communication board that a patient controls with eye blinks and small head movements.

## Language

**Deliberate Blink**: Eyes closed on purpose for about one second; it means "select".
_Avoid_: long blink, intentional blink, click

**Natural Blink**: An ordinary involuntary blink. It must never select anything.
_Avoid_: normal blink, short blink

**Rest**: Eyes closed for three seconds or more. Scanning pauses until the next Deliberate Blink.
_Avoid_: sleep, long blink

**Head Movement**: Turning or tilting the head and holding it for one second; it means "go back".
_Avoid_: nod, head gesture

**Board**: The grid of Tiles shown to the Patient.
_Avoid_: keyboard, menu

**Tile**: One square on the Board.
_Avoid_: button, cell

**Pick**: A Tile the Patient has chosen for the current sentence. At most three.
_Avoid_: selection, word

**Confirmation**: The second Deliberate Blink that an Urgent Tile needs.

**Urgent Tile**: A Tile that calls the nurse once confirmed.
_Avoid_: emergency button

**Request**: Anything the Patient has communicated, saved in the Request Log.
_Avoid_: message, command

**Alert**: The call for a nurse caused by an Urgent Tile. It repeats until Acknowledged.
_Avoid_: alarm (that is only the laptop's sound), notification

**Acknowledge**: A nurse signals that they have seen the Alert.
_Avoid_: dismiss, cancel

**Patient Code**: A code such as P01 used in place of a name.

**Calibration**: Measuring one Patient's own open eyes, closed eyes and resting head position.
