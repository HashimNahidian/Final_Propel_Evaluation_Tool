from __future__ import annotations

from typing import Any


def skill(
    name: str,
    sort_order: int,
    attributes: list[str],
    *,
    day_requirement: str | None = None,
    is_milestone: bool = False,
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "name": name,
        "sort_order": sort_order,
        "attributes": attributes,
    }
    if day_requirement is not None:
        item["day_requirement"] = day_requirement
    if is_milestone:
        item["is_milestone"] = True
    return item


def level(name: str, sort_order: int, skills: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "name": name,
        "sort_order": sort_order,
        "skills": skills,
    }


CURRICULUM_STANDARDS: list[dict[str, Any]] = [
    level(
        "Seahorse",
        1,
        [
            skill("I can put my goggles on", 1, [
                "Swimmer is able to put their goggles on by themselves",
            ]),
            skill("Full Pour-Over", 2, [
                "Full shower bucket dump pour",
                "Swimmer enjoys the pour over with no shock reaction",
            ]),
            skill("Full Assisted Submersion", 3, [
                "Swimmer goes all the way underwater",
                "Vertical submersion with feet on the ground",
                "Swimmer can be holding the instructor's hand, the wall, or lane line",
            ]),
            skill("Unassisted Retrieve ring", 4, [
                "Swimmer fully submerges and retrieves a ring or other toy from bottom of pool",
                "No assistance from the instructor",
                "No holding wall or lane line",
            ]),
            skill("Monkey on the wall", 5, [
                "Self-support monkey on the wall",
                "Feet on wall",
                "Both hands holding",
                "Head back",
                "Ears must be in the water",
            ]),
            skill("Assisted Back Float 10", 6, [
                "Assisted back float for minimum of 10 seconds",
                "Teacher hold is acceptable: swimmer in starfish position, instructor holding side of body",
                "Barbell is acceptable: swimmer holding barbell across hips",
            ]),
            skill("Unassisted Back Float", 7, [
                "Fully independent and confident back float",
                "Minimum of 5 seconds",
            ]),
            skill("Assisted Front Float", 8, [
                "Starfish position",
                "Instructor holding sides of the body",
                "Full face submersion for minimum of 3 seconds",
                "Swimmer either holding breath or blowing bubbles",
            ]),
            skill("Unassisted Front Float", 9, [
                "Fully independent and confident front float",
                "Minimum 5 seconds",
            ]),
            skill("Assisted Safe R Me Step 1", 10, [
                "Swimmer jumps in with assistance",
                "Assistance can be either 1 or 2 hands held",
                "Swimmer must fully submerge",
                "No goggles",
            ]),
            skill("Unassisted Safe R Me Step 1", 11, [
                "Unassisted jump without reaching to instructor",
                "Full submersion",
                "Resurfaces independently",
                "No goggles",
            ]),
        ],
    ),
    level(
        "Sea Otter",
        2,
        [
            skill("Practical Swimming", 12, [
                "Swimmer swims out to the ring, dives down, and retrieves",
                "No breath between swimming to ring and diving",
                "Swim and retrieval should be one fluid motion",
                "Ring must be minimum 8 feet away from wall",
            ]),
            skill("Assisted Back Glide", 13, [
                "Instructor sets body and head position and pushes swimmer back to wall",
                "Swimmer remains in correct position and calmly glides back to wall",
                "Must glide for at least 3 seconds",
            ]),
            skill("Unassisted Back Glide", 14, [
                "Monkey on the wall to start",
                "Swimmer pushes away from wall and assumes correct body, head, and arm position",
                "Glide must be minimum 5 seconds",
            ]),
            skill("Back Kick with Barbell", 15, [
                "Monkey on the wall to start with barbell under hands",
                "Swimmer pushes away from wall and assumes correct body, head, and arm position",
                "Puts barbell under belly button",
                "Kicks 12 feet in 5 seconds or less",
            ]),
            skill("Back Kick to Instructor", 16, [
                "Monkey on the wall to start",
                "Swimmer pushes away from wall and assumes correct body, head, and arm position",
                "Kicks 12 feet in 5 seconds or less",
            ]),
            skill("Back Kick to wall", 17, [
                "Kicking technique does not have to be perfect, just enough to participate in Pufferfish",
                "Instructor gets swimmer set in correct head/body position, then lets them kick back to wall with minimal push",
                "No time limit",
                "Swimmer must make the 12-foot distance",
            ]),
            skill("Assisted Front Glide", 18, [
                "Instructor sets body and head position and pushes swimmer back to wall",
                "Swimmer remains in correct position and calmly glides back to wall",
                "Must glide for at least 3 seconds",
            ]),
            skill("Unassisted Front Glide", 19, [
                "Starting from wall, swimmer starts themselves with eyes down and arms out",
                "Swimmer glides for 5 or more seconds",
                "Maintain correct arm and head position throughout",
            ]),
            skill("Front Kick 12 feet", 20, [
                "Swimmer starts themselves",
                "Kicks in #11 position",
                "Travels 12 feet",
                "No instructor assistance",
            ]),
            skill("Front Kick 12 feet, less than 5 seconds", 21, [
                "Swimmer starts themselves",
                "Kicks in #11 position",
                "Travels 12 feet",
                "No instructor assistance",
                "Covers distance in 5 seconds or less",
            ]),
            skill("Safe R Me Step 2 with goggles", 22, [
                "Jump from wall",
                "Submerge",
                "Swim back immediately without help from instructor",
                "Does not wipe water or hair from face before getting to wall",
                "Goggles may be worn",
            ]),
            skill("Safe R Me Step 2 no goggles", 23, [
                "Jump from wall",
                "Submerge",
                "Swim back immediately without help from instructor",
                "Does not wipe water or hair from face before getting to wall",
                "No goggles",
            ]),
        ],
    ),
    level(
        "Pufferfish",
        3,
        [
            skill("Bobs - Rhythmic Breathing", 24, [
                "Stay submerged for at least 3 seconds",
                "No pause when coming up for a breath",
                "Continuous up/down motion",
            ]),
            skill("Number 11 Front Kick", 25, [
                "Perform the correct start",
                "Remain balanced",
                "Maintain correct head and arm position with eyes down",
                "Arms touch the head behind the ears and extend straight out from shoulder",
                "Maintain a small fast kick from the hip with relaxed knees and ankles",
                "20 feet",
            ]),
            skill("Back Kick", 26, [
                "Display proper kicking technique",
                "Maintain consistent small fast kick",
                "Maintain a horizontal body position",
                "Achieve and maintain momentum",
                "Kick at least 20 feet in under 5 seconds",
                "Eyes straight up",
                "Water makes a ring around the face from chin to forehead",
                "Achieve back balance soon after pushing off wall or starting from instructor",
                "Keep knee and ankle joints relaxed and floppy",
                "Foot sweeps up with top of foot leading to surface",
            ]),
            skill("1 up 1 down back kick 20 feet", 27, [
                "1 arm up touching the ear, other arm at the side",
                "Display proper kicking technique",
                "Maintain consistent small fast kick",
                "Maintain a horizontal body position",
                "Achieve and maintain momentum",
                "Kick at least 20 feet in under 5 seconds",
                "Eyes straight up",
                "Water makes a ring around the face from chin to forehead",
                "Achieve back balance soon after pushing off wall or starting from instructor",
                "Keep knee and ankle joints relaxed and floppy",
                "Foot sweeps up with top of foot leading to surface",
            ]),
            skill("Unassisted Rollover", 28, [
                "Swimmer performs a front-to-back roll in Body Roll Kick well enough to stay on back for a breath",
                "Does not sink underwater within 5 seconds of roll",
                "Arm up does not drop to side or past 90 degrees from head",
                "Swimmer continues forward progress",
                "Safety skill",
            ]),
            skill("Body Roll Kick 24 Feet", 29, [
                "Maintain balance and momentum on both front and back before and after roll",
                "Feet should remain at or close to the surface",
                "If feet go below surface, swimmer recovers within 3 seconds",
                "Display proper kicking technique",
                "Maintain consistent small fast kick",
                "Roll using hips and shoulders with little to no head movement",
                "Stays 3 seconds on front and 3 on back",
                "Distance of 24 feet",
            ]),
            skill("Standing Freestyle Arms", 30, [
                "Keep arms straight",
                "Rotate torso side to side in rhythm with arm strokes",
                "Keep head still looking straight forward",
                "Arms brush hip on the way down and ear on the way up",
            ]),
            skill("Basic Freestyle - Kick CoordinationPropulsion", 31, [
                "Swimmer maintains a consistent kick for the entire distance",
                "Without disrupting or changing kick, swimmer completes 4 arm strokes",
            ]),
            skill("Basic Freestyle - Arm Stroke Coordination", 32, [
                "Swim with proper head position and horizontal body balance",
                "Display proper kicking technique and consistent kick",
                "Pull full length on arm strokes from head to hip with hand",
                "Coordinate arm and leg movement together",
                "Neither element suffers during 4 arms",
                "Gentle hand entry with no excessive splashing or slapping",
                "Head stays still with eyes down and top of head pointing in travel direction",
                "Closed or nearly closed fingers during arm strokes",
                "Blow bubbles",
            ]),
            skill("Basic Catch-Up Freestyle", 33, [
                "Everything from above milestone skills",
                "Maintain correct catch-up arm timing throughout",
                "Return to #11 position after each arm stroke",
                "At least 4 arm strokes",
            ]),
            skill("Safe R Me Step 3", 34, [
                "Jump in",
                "Come up to float on back for 5 seconds",
                "Return to wall",
                "Face stays out of water so swimmer can breathe the whole time",
            ]),
        ],
    ),
    level(
        "Octopus",
        4,
        [
            skill("Body Roll Kick 30 feet", 35, [
                "Maintain balance and momentum on both front and back before and after roll",
                "Feet should remain at or close to the surface",
                "Display proper kicking technique",
                "Maintain consistent small fast kick",
                "Roll using hips and shoulders with little to no head movement",
                "Stays 3 seconds on front and 3 on back",
                "Perform at least 2 full cycles rolling to alternating sides",
                "Distance of 30 feet",
            ]),
            skill("Basic Rock n Roll Freestyle", 36, [
                "Count 3 arm strokes and roll to back without losing balance or momentum",
                "Swim with correct body position and balance",
                "Consistent proper kick including during roll",
                "Full strokes reaching as far forward and back as possible",
                "Perform catch-up stroke with one hand always out in front",
                "Roll as the arm reaches ear and extends forward",
                "Hold roll arm straight up by head during roll and while on back",
                "Straight arms with fingers closed or nearly closed",
            ]),
            skill("Continuous Rock n Roll Freestyle", 37, [
                "For 8 yards",
                "Swim with correct body position and balance",
                "Consistent proper kick including during roll",
                "Full strokes reaching as far forward and back as possible",
                "Perform catch-up stroke with one hand always out in front",
                "Roll as the arm reaches ear and extends forward",
                "Blow bubbles instead of holding breath",
                "Coordinate arms and body roll with rock and roll count",
                "Arm pushes face back into water",
                "Hold roll arm straight up by head during roll and while on back",
                "Straight arms with fingers closed or nearly closed",
            ]),
            skill("Standing Side Breathing", 38, [
                "Head close to fully submerged while blowing bubbles",
                "Head and shoulders start turning to side immediately after breathing hand drops off lane rope to perform arm stroke",
                "Ear on shoulder and head low in water during breath",
                "Head should be partially submerged",
                "Face enters water before arm returns to lane rope",
                "Small fast breath keeping with timing",
                "Correctly count 3 arm strokes before breathing",
            ]),
            skill("1 up 1 down Back Kick 30 feet", 39, [
                "1 arm up touching ear, other arm at side",
                "Display proper kicking technique and maintain consistent small fast kick",
                "Knees stay below surface while feet make a small splash on each kick",
                "Eyes straight up",
                "Water makes a ring around face from chin to forehead",
                "Achieve back balance soon after pushing off wall or starting from instructor",
                "Keep knee and ankle joints relaxed and floppy",
                "Done back to instructor with no push",
            ]),
            skill("Backstroke Arm Strokes", 40, [
                "Complete the pull all the way to the hip",
                "Hand enters above the head",
                "Underwater pull comes down the sides of swimmer's body",
                "No underwater scooping motion",
                "Stroke with straight arms above water",
                "Hand exits thumb-first after pull and enters pinky-first",
            ]),
            skill("Basic Backstroke", 41, [
                "Maintain horizontal balance throughout activity",
                "Keep a consistent proper kick with feet coming up to surface",
                "Simultaneous arm tempo and arms do not stop at hips",
                "Complete pull all the way to hip",
                "Hand enters above head",
                "Stroke with straight arms above water",
                "Hand exits thumb-first after pull and enters pinky-first",
                "Swim in a straight line",
            ]),
            skill("Treading Water 10 seconds", 42, [
                "Maintain vertical body position with head above water",
                "Comfortably remain in position for at least 10 seconds",
            ]),
            skill("Treading Water 30 seconds", 43, [
                "Maintain vertical body position with head above water",
                "Comfortably remain in position for at least 30 seconds",
            ]),
        ],
    ),
    level(
        "Spotted Eagle Ray",
        5,
        [
            skill("Freestyle Side Breathing Technique", 44, [
                "Consistently take breath to the side by turning body and head with no upward movement of head",
                "Breathe by turning hips and shoulders to side with minimal head movement",
                "Proper air exchange and rhythmic breathing",
                "Blow bubbles underwater",
                "Take small fast breaths",
                "Arm does not stop during pull/recovery",
                "Begin body rotation as soon as hand drops to begin pull",
                "Face goes back into water just before hand fully recovers to front",
            ]),
            skill("Freestyle Continuous Flutter Kick", 45, [
                "Maintain a steady small fast flutter kick from start to finish",
                "Especially while breathing",
            ]),
            skill("Catch-Up Freestyle Swimming", 46, [
                "Maintain a steady kick throughout the activity, especially when breathing",
                "Follow correct 3 strokes and breathe pattern",
                "Breathe by turning hips and shoulders to side with minimal head movement",
                "Begin body rotation as soon as hand begins the pull",
                "Face goes back into water just before hand fully recovers to the noodle",
                "Proper air exchange",
                "Blow bubbles underwater",
                "Take small fast breaths",
                "Arm does not stop, though it may slow down, during pull/recovery",
                "Swimmer should not be huffing and puffing after or during the activity",
                "Fingers not wide open",
                "Pull full range of motion",
                "Reach as far forward and back as possible",
                "Keep arms straight the whole time",
            ]),
            skill("Rotated 1 Up 1 Down Back Kick", 47, [
                "One arm up touching head just behind ear",
                "Opposite arm at side",
                "Remain in rotated position with shoulder visible at surface and hips turned slightly",
                "Kick slightly sideways rather than straight up and down",
                "Maintain proper head position",
                "Do not tilt head to touch arm",
            ]),
            skill("Backstroke", 48, [
                "Everything from Octopus",
                "Proper hand entry with pinky first",
                "Hand is outside shoulder line",
                "Proper body rotation",
                "Shoulder clears water before hand comes out",
            ]),
            skill("Butterfly Dolphin Kick", 49, [
                "Relaxed undulating body position through entire activity",
                "Keep feet together or close to touching",
                "Proper undulation starts with pushing head and chest down at same time as feet push down",
                "Return to horizontal body position at surface between each pulse",
            ]),
            skill("Basic Breaststroke Kick", 50, [
                "Kick begins and ends with legs straight and squeezed together",
                "Move feet and legs symmetrically together throughout kick",
                "Turn feet out at some point during kick",
                "Feet do not have to remain turned out through whole kicking phase",
                "Repeat for at least 3 consecutive kicks",
                "Maintain forward progress generated from kick during the 3 consecutive kicks",
            ]),
            skill("Sitting Dive", 51, [
                "Maintain a tight streamline position throughout dive and glide",
                "Enter water at an angle that takes body under water",
                "Glide just below surface of water",
            ]),
            skill("Somersault", 52, [
                "Perform a full somersault underwater",
                "Knees tucked into chest",
                "Head tucked into chest",
                "Little to no help from arms",
                "Blow bubbles out of nose and not get water in nose",
            ]),
        ],
    ),
]


def curriculum_counts() -> tuple[int, int, int]:
    level_count = len(CURRICULUM_STANDARDS)
    skill_count = sum(len(level_data["skills"]) for level_data in CURRICULUM_STANDARDS)
    attribute_count = sum(
        len(skill_data["attributes"])
        for level_data in CURRICULUM_STANDARDS
        for skill_data in level_data["skills"]
    )
    return level_count, skill_count, attribute_count
