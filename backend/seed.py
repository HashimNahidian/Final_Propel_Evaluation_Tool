from __future__ import annotations

from datetime import date, timedelta

from dotenv import load_dotenv
from sqlalchemy import select

import models
from curriculum_standards import curriculum_counts
from curriculum_sync import apply_curriculum_sync, format_sync_summary
from db import SessionLocal
from security import hash_password


def get_or_create_user(
    db,
    *,
    full_name: str,
    username: str,
    email: str,
    password: str,
    role: models.UserRole,
    school_id: int,
    is_active: bool = True,
) -> models.User:
    normalized_username = username.strip().lower()
    normalized_email = email.strip().lower()
    user = db.scalar(
        select(models.User).where(
            models.User.school_id == school_id,
            (models.User.username == normalized_username) | (models.User.email == normalized_email),
        )
    )
    if user is None:
        user = db.scalar(select(models.User).where(models.User.email == normalized_email))
    if user:
        user.full_name = full_name
        user.school_id = school_id
        user.username = normalized_username
        user.role = role
        user.is_active = is_active
        user.email = normalized_email
        user.password_hash = hash_password(password)
        return user
    user = models.User(
        school_id=school_id,
        full_name=full_name,
        username=normalized_username,
        email=normalized_email,
        password_hash=hash_password(password),
        role=role,
        is_active=is_active,
    )
    db.add(user)
    db.flush()
    return user


SAMPLE_EVALUATIONS = [
    {
        "level": "Seahorse",
        "skill": "Full Pour-Over",
        "instructor": "alex@propel.local",
        "supervisor": "casey@propel.local",
        "ratings": [
            ("Full shower bucket dump pour", 4),
            ("Swimmer enjoys the pour over with no shock reaction", 5),
        ],
    },
    {
        "level": "Seahorse",
        "skill": "Unassisted Back Float",
        "instructor": "jordan@propel.local",
        "supervisor": "taylor@propel.local",
        "ratings": [
            ("Fully independent and confident back float", 3),
            ("Minimum of 5 seconds", 3),
        ],
    },
    {
        "level": "Sea Otter",
        "skill": "Practical Swimming",
        "instructor": "alex@propel.local",
        "supervisor": "taylor@propel.local",
        "ratings": [
            ("Swimmer swims out to the ring, dives down, and retrieves", 5),
            ("No breath between swimming to ring and diving", 5),
            ("Swim and retrieval should be one fluid motion", 4),
            ("Ring must be minimum 8 feet away from wall", 5),
        ],
    },
    {
        "level": "Sea Otter",
        "skill": "Unassisted Back Glide",
        "instructor": "jordan@propel.local",
        "supervisor": "casey@propel.local",
        "ratings": [
            ("Monkey on the wall to start", 2),
            ("Swimmer pushes away from wall and assumes correct body, head, and arm position", 2),
            ("Glide must be minimum 5 seconds", 3),
        ],
    },
    {
        "level": "Pufferfish",
        "skill": "Bobs - Rhythmic Breathing",
        "instructor": "alex@propel.local",
        "supervisor": "casey@propel.local",
        "ratings": [
            ("Stay submerged for at least 3 seconds", 4),
            ("No pause when coming up for a breath", 4),
            ("Continuous up/down motion", 4),
        ],
    },
    {
        "level": "Pufferfish",
        "skill": "Back Kick",
        "instructor": "jordan@propel.local",
        "supervisor": "taylor@propel.local",
        "ratings": [
            ("Display proper kicking technique", 5),
            ("Maintain consistent small fast kick", 5),
            ("Maintain a horizontal body position", 5),
            ("Kick at least 20 feet in under 5 seconds", 4),
        ],
    },
    {
        "level": "Octopus",
        "skill": "Body Roll Kick 30 feet",
        "instructor": "alex@propel.local",
        "supervisor": "taylor@propel.local",
        "ratings": [
            ("Maintain balance and momentum on both front and back before and after roll", 3),
            ("Display proper kicking technique", 3),
            ("Stays 3 seconds on front and 3 on back", 2),
            ("Distance of 30 feet", 3),
        ],
    },
    {
        "level": "Octopus",
        "skill": "Basic Rock n Roll Freestyle",
        "instructor": "jordan@propel.local",
        "supervisor": "casey@propel.local",
        "ratings": [
            ("Count 3 arm strokes and roll to back without losing balance or momentum", 4),
            ("Perform catch-up stroke with one hand always out in front", 5),
            ("Full strokes reaching as far forward and back as possible", 4),
        ],
    },
    {
        "level": "Spotted Eagle Ray",
        "skill": "Freestyle Side Breathing Technique",
        "instructor": "alex@propel.local",
        "supervisor": "casey@propel.local",
        "ratings": [
            ("Consistently take breath to the side by turning body and head with no upward movement of head", 5),
            ("Proper air exchange and rhythmic breathing", 5),
            ("Face goes back into water just before hand fully recovers to front", 5),
        ],
    },
    {
        "level": "Spotted Eagle Ray",
        "skill": "Catch-Up Freestyle Swimming",
        "instructor": "jordan@propel.local",
        "supervisor": "taylor@propel.local",
        "ratings": [
            ("Maintain a steady kick throughout the activity, especially when breathing", 1),
            ("Follow correct 3 strokes and breathe pattern", 2),
            ("Breathe by turning hips and shoulders to side with minimal head movement", 2),
        ],
    },
]


def seed_sample_evaluations(db, school_id: int) -> int:
    created = 0
    for ev in SAMPLE_EVALUATIONS:
        instructor = db.scalar(
            select(models.User).where(
                models.User.school_id == school_id,
                models.User.email == ev["instructor"],
            )
        )
        supervisor = db.scalar(
            select(models.User).where(
                models.User.school_id == school_id,
                models.User.email == ev["supervisor"],
            )
        )
        skill = db.scalar(
            select(models.Skill)
            .join(models.Level, models.Skill.level_id == models.Level.id)
            .where(
                models.Level.school_id == school_id,
                models.Level.name == ev["level"],
                models.Skill.name == ev["skill"],
            )
        )
        if not instructor or not supervisor or not skill:
            print(f"  SKIP: missing data for {ev['level']} / {ev['skill']}")
            continue

        existing = db.scalar(
            select(models.Evaluation).where(
                models.Evaluation.instructor_id == instructor.id,
                models.Evaluation.supervisor_id == supervisor.id,
                models.Evaluation.skill_id == skill.id,
            )
        )
        if existing:
            continue

        evaluation = models.Evaluation(
            school_id=school_id,
            instructor_id=instructor.id,
            supervisor_id=supervisor.id,
            skill_id=skill.id,
        )
        db.add(evaluation)
        db.flush()

        ratings: list[int] = []
        for attr_name, rating in ev["ratings"]:
            attr = db.scalar(
                select(models.Attribute).where(
                    models.Attribute.school_id == school_id,
                    models.Attribute.name == attr_name,
                )
            )
            if attr is None:
                continue
            db.add(
                models.EvaluationRating(
                    evaluation_id=evaluation.id,
                    attribute_id=attr.id,
                    rating=rating,
                )
            )
            ratings.append(rating)

        if ratings:
            evaluation.final_grade = round(sum(ratings) / len(ratings))

        created += 1

    return created


def seed_sample_attendance(db, school_id: int) -> int:
    today = date.today()
    entries = [
        {
            "attendance_date": today,
            "instructor_email": "alex@propel.local",
            "supervisor_email": "casey@propel.local",
            "status": models.AttendanceStatus.PRESENT,
            "notes": "Opened the first morning lesson block.",
        },
        {
            "attendance_date": today,
            "instructor_email": "jordan@propel.local",
            "supervisor_email": "casey@propel.local",
            "status": models.AttendanceStatus.LATE,
            "notes": "Arrived after deck setup due to traffic.",
        },
        {
            "attendance_date": today - timedelta(days=1),
            "instructor_email": "instructor@propel.local",
            "supervisor_email": "taylor@propel.local",
            "status": models.AttendanceStatus.ABSENT,
            "notes": "Called out sick before the afternoon shift.",
        },
        {
            "attendance_date": today - timedelta(days=1),
            "instructor_email": "alex@propel.local",
            "supervisor_email": "taylor@propel.local",
            "status": models.AttendanceStatus.PRESENT,
            "notes": "Covered extra private lesson block.",
        },
    ]

    created = 0
    for entry in entries:
        instructor = db.scalar(
            select(models.User).where(
                models.User.school_id == school_id,
                models.User.email == entry["instructor_email"],
            )
        )
        supervisor = db.scalar(
            select(models.User).where(
                models.User.school_id == school_id,
                models.User.email == entry["supervisor_email"],
            )
        )
        if not instructor or not supervisor:
            continue

        existing = db.scalar(
            select(models.AttendanceRecord).where(
                models.AttendanceRecord.school_id == school_id,
                models.AttendanceRecord.attendance_date == entry["attendance_date"],
                models.AttendanceRecord.instructor_id == instructor.id,
            )
        )
        if existing:
            existing.supervisor_id = supervisor.id
            existing.supervisor_name_snapshot = supervisor.full_name
            existing.supervisor_role_snapshot = supervisor.role
            existing.status = entry["status"]
            existing.notes = entry["notes"]
            continue

        db.add(
            models.AttendanceRecord(
                school_id=school_id,
                attendance_date=entry["attendance_date"],
                instructor_id=instructor.id,
                instructor_name_snapshot=instructor.full_name,
                instructor_role_snapshot=instructor.role,
                supervisor_id=supervisor.id,
                supervisor_name_snapshot=supervisor.full_name,
                supervisor_role_snapshot=supervisor.role,
                status=entry["status"],
                notes=entry["notes"],
            )
        )
        created += 1
    return created


def seed() -> None:
    load_dotenv()
    with SessionLocal() as db:
        school = db.scalar(select(models.School).where(models.School.name == "Default School"))
        if not school:
            school = models.School(name="Default School")
            db.add(school)
            db.flush()

        get_or_create_user(
            db,
            full_name="Mia Manager",
            username="mia_manager",
            email="manager@propel.local",
            password="Propel123!",
            role=models.UserRole.MANAGER,
            school_id=school.id,
        )
        get_or_create_user(
            db,
            full_name="Sam Supervisor",
            username="sam_supervisor",
            email="supervisor@propel.local",
            password="Propel123!",
            role=models.UserRole.SUPERVISOR,
            school_id=school.id,
        )
        get_or_create_user(
            db,
            full_name="Sarah Johnson",
            username="sarah_johnson",
            email="instructor@propel.local",
            password="Propel123!",
            role=models.UserRole.INSTRUCTOR,
            school_id=school.id,
        )
        get_or_create_user(
            db,
            full_name="Alex Rivera",
            username="alex_rivera",
            email="alex@propel.local",
            password="Propel123!",
            role=models.UserRole.INSTRUCTOR,
            school_id=school.id,
        )
        get_or_create_user(
            db,
            full_name="Jordan Lee",
            username="jordan_lee",
            email="jordan@propel.local",
            password="Propel123!",
            role=models.UserRole.INSTRUCTOR,
            school_id=school.id,
        )
        get_or_create_user(
            db,
            full_name="Casey Morgan",
            username="casey_morgan",
            email="casey@propel.local",
            password="Propel123!",
            role=models.UserRole.SUPERVISOR,
            school_id=school.id,
        )
        get_or_create_user(
            db,
            full_name="Taylor Brooks",
            username="taylor_brooks",
            email="taylor@propel.local",
            password="Propel123!",
            role=models.UserRole.SUPERVISOR,
            school_id=school.id,
        )

        curriculum_summary = apply_curriculum_sync(db, school.id)
        sample_count = seed_sample_evaluations(db, school.id)
        attendance_count = seed_sample_attendance(db, school.id)
        db.commit()

    level_count, skill_count, attribute_count = curriculum_counts()
    print("Seed complete.")
    print("Login credentials (password: Propel123!):")
    print("  mia_manager      (Manager    - Mia Manager)")
    print("  sam_supervisor   (Supervisor - Sam Supervisor)")
    print("  sarah_johnson    (Instructor - Sarah Johnson)")
    print("  alex_rivera      (Instructor - Alex Rivera)")
    print("  jordan_lee       (Instructor - Jordan Lee)")
    print("  casey_morgan     (Supervisor - Casey Morgan)")
    print("  taylor_brooks    (Supervisor - Taylor Brooks)")
    print(f"Curriculum standards: {level_count} levels, {skill_count} skills, {attribute_count} attributes.")
    print(f"Curriculum sync summary: {format_sync_summary(curriculum_summary)}")
    print(f"Sample evaluations: {sample_count} created.")
    print(f"Sample attendance records: {attendance_count} created.")


if __name__ == "__main__":
    seed()
