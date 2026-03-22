from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, TypeVar

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from curriculum_standards import CURRICULUM_STANDARDS
from models import Attribute, Evaluation, Level, ReevaluationRequest, ScheduledEvaluation, Skill, SkillAttribute


T = TypeVar("T")
LEGACY_SKILL_ALIASES: dict[tuple[str, str], str] = {
    ("seahorse", "icanputmygoggleon"): "I can put my goggles on",
    ("seahorse", "assistedbackfloat"): "Assisted Back Float 10",
}


def normalize_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.strip().lower())


@dataclass
class CurriculumSyncSummary:
    added_levels: list[str] = field(default_factory=list)
    renamed_levels: list[str] = field(default_factory=list)
    added_skills: list[str] = field(default_factory=list)
    renamed_skills: list[str] = field(default_factory=list)
    moved_skills: list[str] = field(default_factory=list)
    merged_skills: list[str] = field(default_factory=list)
    added_attributes: list[str] = field(default_factory=list)
    renamed_attributes: list[str] = field(default_factory=list)
    linked_attributes: list[str] = field(default_factory=list)
    unlinked_attributes: list[str] = field(default_factory=list)
    archived_attributes: list[str] = field(default_factory=list)
    skipped_unchanged: list[str] = field(default_factory=list)


def _append_once(items: list[str], value: str) -> None:
    if value not in items:
        items.append(value)


def _load_school_levels(db: Session, school_id: int) -> list[Level]:
    return db.scalars(select(Level).where(Level.school_id == school_id)).all()


def _load_school_skills(db: Session, school_id: int) -> list[Skill]:
    return db.scalars(
        select(Skill)
        .join(Level, Skill.level_id == Level.id)
        .where(Level.school_id == school_id)
    ).all()


def _load_school_attributes(db: Session, school_id: int) -> list[Attribute]:
    return db.scalars(select(Attribute).where(Attribute.school_id == school_id)).all()


def _level_display(level: Level) -> str:
    return level.name


def _skill_display(skill: Skill, level_name: str | None = None) -> str:
    if level_name:
        return f"{level_name} -> {skill.name}"
    return skill.name


def _attribute_display(skill_name: str, attribute_name: str) -> str:
    return f"{skill_name} -> {attribute_name}"


def _skill_match_keys(level_name: str, canonical_skill_name: str) -> set[str]:
    canonical_level_key = normalize_key(level_name)
    canonical_skill_key = normalize_key(canonical_skill_name)
    keys = {canonical_skill_key}
    for (level_key, alias_key), target_name in LEGACY_SKILL_ALIASES.items():
        if level_key == canonical_level_key and normalize_key(target_name) == canonical_skill_key:
            keys.add(alias_key)
    return keys


def _pick_best_match(items: list[T], canonical_name: str, name_getter: Callable[[T], str]) -> T | None:
    if not items:
        return None
    exact = next((item for item in items if name_getter(item) == canonical_name), None)
    if exact is not None:
        return exact
    active = next((item for item in items if getattr(item, "is_active", False)), None)
    if active is not None:
        return active
    return min(items, key=lambda item: getattr(item, "id", 0))


def _merge_skill_references(db: Session, source_skill: Skill, target_skill: Skill, summary: CurriculumSyncSummary) -> None:
    if source_skill.id == target_skill.id:
        return

    existing_target_attr_ids = set(
        db.scalars(
            select(SkillAttribute.attribute_id).where(SkillAttribute.skill_id == target_skill.id)
        ).all()
    )
    source_links = db.scalars(select(SkillAttribute).where(SkillAttribute.skill_id == source_skill.id)).all()
    for link in source_links:
        if link.attribute_id in existing_target_attr_ids:
            db.delete(link)
            continue
        link.skill_id = target_skill.id
        existing_target_attr_ids.add(link.attribute_id)

    db.execute(update(Evaluation).where(Evaluation.skill_id == source_skill.id).values(skill_id=target_skill.id))
    db.execute(
        update(ReevaluationRequest).where(ReevaluationRequest.skill_id == source_skill.id).values(skill_id=target_skill.id)
    )
    db.execute(
        update(ScheduledEvaluation).where(ScheduledEvaluation.skill_id == source_skill.id).values(skill_id=target_skill.id)
    )
    _append_once(summary.merged_skills, f"{source_skill.name} -> {target_skill.name}")
    db.flush()
    db.delete(source_skill)
    db.flush()


def _archive_attribute_if_unused(db: Session, attribute: Attribute, summary: CurriculumSyncSummary) -> None:
    has_links = db.scalar(
        select(SkillAttribute.attribute_id).where(SkillAttribute.attribute_id == attribute.id)
    )
    if has_links is None and attribute.is_active:
        attribute.is_active = False
        _append_once(summary.archived_attributes, attribute.name)


def sync_curriculum_for_school(db: Session, school_id: int) -> CurriculumSyncSummary:
    summary = CurriculumSyncSummary()

    levels = _load_school_levels(db, school_id)
    skills = _load_school_skills(db, school_id)
    attributes = _load_school_attributes(db, school_id)

    for level_data in CURRICULUM_STANDARDS:
        canonical_level_name = str(level_data["name"])
        level_matches = [level for level in levels if normalize_key(level.name) == normalize_key(canonical_level_name)]
        level = _pick_best_match(level_matches, canonical_level_name, lambda item: item.name)
        if level is None:
            level = Level(
                school_id=school_id,
                name=canonical_level_name,
                sort_order=int(level_data["sort_order"]),
                is_active=True,
            )
            db.add(level)
            db.flush()
            levels.append(level)
            summary.added_levels.append(canonical_level_name)
        else:
            if level.name != canonical_level_name:
                summary.renamed_levels.append(f"{level.name} -> {canonical_level_name}")
                level.name = canonical_level_name
            if level.sort_order != int(level_data["sort_order"]):
                level.sort_order = int(level_data["sort_order"])
            if not level.is_active:
                level.is_active = True

        level_name = level.name

        for skill_data in level_data["skills"]:
            canonical_skill_name = str(skill_data["name"])
            skill_match_keys = _skill_match_keys(level_name, canonical_skill_name)
            skill_matches = [skill for skill in skills if normalize_key(skill.name) in skill_match_keys]
            skill = _pick_best_match(
                [item for item in skill_matches if item.level_id == level.id] or skill_matches,
                canonical_skill_name,
                lambda item: item.name,
            )
            if skill is None:
                skill = Skill(
                    level_id=level.id,
                    name=canonical_skill_name,
                    sort_order=int(skill_data["sort_order"]),
                    day_requirement=skill_data.get("day_requirement"),
                    is_milestone=bool(skill_data.get("is_milestone", False)),
                    is_active=True,
                )
                db.add(skill)
                db.flush()
                skills.append(skill)
                summary.added_skills.append(_skill_display(skill, level_name))
            else:
                if skill.name != canonical_skill_name:
                    summary.renamed_skills.append(f"{skill.name} -> {canonical_skill_name}")
                    skill.name = canonical_skill_name
                if skill.level_id != level.id:
                    summary.moved_skills.append(f"{skill.name} -> {level_name}")
                    skill.level_id = level.id
                if skill.sort_order != int(skill_data["sort_order"]):
                    skill.sort_order = int(skill_data["sort_order"])
                if skill.day_requirement != skill_data.get("day_requirement"):
                    skill.day_requirement = skill_data.get("day_requirement")
                if skill.is_milestone != bool(skill_data.get("is_milestone", False)):
                    skill.is_milestone = bool(skill_data.get("is_milestone", False))
                if not skill.is_active:
                    skill.is_active = True

            duplicate_skill_matches = [item for item in skill_matches if item.id != skill.id]
            for duplicate_skill in duplicate_skill_matches:
                _merge_skill_references(db, duplicate_skill, skill, summary)
                skills = [item for item in skills if item.id != duplicate_skill.id]

            current_links = {
                link.attribute_id: link
                for link in db.scalars(select(SkillAttribute).where(SkillAttribute.skill_id == skill.id)).all()
            }
            canonical_attribute_ids: list[int] = []

            for index, attribute_name in enumerate(skill_data["attributes"], start=1):
                exact_attribute = next((attribute for attribute in attributes if attribute.name == attribute_name), None)
                if exact_attribute is not None:
                    attribute = exact_attribute
                else:
                    attribute_matches = [
                        attribute for attribute in attributes if normalize_key(attribute.name) == normalize_key(attribute_name)
                    ]
                    linked_matches = [attribute for attribute in attribute_matches if attribute.id in current_links]
                    attribute = _pick_best_match(linked_matches or attribute_matches, attribute_name, lambda item: item.name)
                if attribute is None:
                    attribute = Attribute(
                        school_id=school_id,
                        name=attribute_name,
                        description=None,
                        sort_order=index,
                        is_active=True,
                    )
                    db.add(attribute)
                    db.flush()
                    attributes.append(attribute)
                    summary.added_attributes.append(_attribute_display(skill.name, attribute_name))
                else:
                    if attribute.name != attribute_name:
                        summary.renamed_attributes.append(f"{attribute.name} -> {attribute_name}")
                        attribute.name = attribute_name
                    if attribute.sort_order != index:
                        attribute.sort_order = index
                    if not attribute.is_active:
                        attribute.is_active = True

                canonical_attribute_ids.append(attribute.id)
                link = current_links.get(attribute.id)
                if link is None:
                    db.add(SkillAttribute(skill_id=skill.id, attribute_id=attribute.id, sort_order=index))
                    summary.linked_attributes.append(_attribute_display(skill.name, attribute.name))
                elif link.sort_order != index:
                    link.sort_order = index

            for attribute_id, link in list(current_links.items()):
                if attribute_id in canonical_attribute_ids:
                    continue
                attribute = db.get(Attribute, attribute_id)
                if attribute is None:
                    continue
                db.delete(link)
                summary.unlinked_attributes.append(_attribute_display(skill.name, attribute.name))
                db.flush()
                _archive_attribute_if_unused(db, attribute, summary)

            if (
                _skill_display(skill, level_name) not in summary.added_skills
                and skill.name == canonical_skill_name
                and skill.level_id == level.id
            ):
                _append_once(summary.skipped_unchanged, _skill_display(skill, level_name))

    db.flush()
    return summary


def apply_curriculum_sync(db: Session, school_id: int) -> CurriculumSyncSummary:
    summary = sync_curriculum_for_school(db, school_id)
    db.commit()
    return summary


def format_sync_summary(summary: CurriculumSyncSummary) -> str:
    parts = [
        f"added levels: {len(summary.added_levels)}",
        f"renamed levels: {len(summary.renamed_levels)}",
        f"added skills: {len(summary.added_skills)}",
        f"renamed skills: {len(summary.renamed_skills)}",
        f"moved skills: {len(summary.moved_skills)}",
        f"merged skills: {len(summary.merged_skills)}",
        f"added attributes: {len(summary.added_attributes)}",
        f"renamed attributes: {len(summary.renamed_attributes)}",
        f"linked attributes: {len(summary.linked_attributes)}",
        f"unlinked attributes: {len(summary.unlinked_attributes)}",
        f"archived attributes: {len(summary.archived_attributes)}",
    ]
    return ", ".join(parts)
