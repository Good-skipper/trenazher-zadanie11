# -*- coding: utf-8 -*-
"""Тренажёр «ОГЭ, задание 11: анализ средств выразительности» (9 класс).

Этапы: теория → регистрация (ФИ + класс) → режим (тренировка/зачёт) → практика
(указать, в каких предложениях средством выразительности является названный
троп; вписать цифры верных ответов) → результат. Ответ проверяется как
множество цифр: порядок, пробелы и запятые не важны (134 = 431 = 1, 3, 4).
Результаты пишутся в Google Sheets (вкладка «результаты_задание11» общей
таблицы тренажёров); при сбое — очередь повтора + локальный CSV.
Пароль учителя — раздел статистики.

Специфика тренажёра (в этом файле и bank.py): банк, нормализация ответа
«множество цифр 1–5», экран вопроса/разбора с пятью предложениями, разрез
журнала по 5 тропам. Общий код всех тренажёров — в core.py (ядро; версия
видна в разделе учителя).
"""

from __future__ import annotations

import re

import streamlit as st

import bank
import core

CFG = {
    # интерфейс
    "page_title": "Тренажёр: ОГЭ задание 11 (9 класс)",
    "page_icon": "📝",
    "header": "📝 Тренажёр: ОГЭ, задание 11",
    "subheader": "**Анализ средств выразительности · 9 класс**",
    "intro_md": ("Дальше: регистрация → тренировка или зачёт. В каждом задании нужно "
                 "указать, в каких предложениях средством выразительности речи является "
                 "названный троп (2–3 верных ответа), и вписать номера ответов цифрами "
                 "(например: 134). Порядок цифр не важен."),
    "sidebar_md": "### Тренажёр\n**ОГЭ, задание 11** · средства выразительности · 9 класс",
    "grade_example": "9а",
    # попытка
    "quiz_size": bank.QUIZ_SIZE,
    "quiz_time_min": bank.QUIZ_TIME_MIN,
    "answer_placeholder": "например, 134",
    "answer_max_chars": 8,
    "empty_answer_msg": "Впиши номера ответов цифрами.",
    # журнал
    "worksheet_default": bank.WORKSHEET_DEFAULT,
    "use_worksheet_secret": True,
    "csv_filename": bank.CSV_NAME,
    "columns": bank.JOURNAL_COLUMNS,
    "numeric_columns": bank.JOURNAL_NUMERIC,
    "legacy_header": None,
    # контент и колбэки
    "theory_md": bank.THEORY_MARKDOWN,
    "build_quiz": lambda mode: bank.build_quiz(bank.QUIZ_SIZE),
}

st.set_page_config(page_title=CFG["page_title"], page_icon=CFG["page_icon"],
                   layout="centered")
core.init_state()
core.validate_bank_guard()


# ------------------------------------------------------------------ колбэки журнала
def _unanswered_entry(q: dict) -> dict:
    return {"trop": q["trop"], "options": q["options"], "given": "—",
            "right": " / ".join(q["keys"]), "ok": False}


def _mistakes_line(a: dict) -> str:
    return (f"{a['trop']} — «{a['options'][0][:45]}…»: дано «{a['given']}», "
            f"верно «{a['right']}»")


def _stat_columns(answers: list[dict]) -> dict:
    # разрез по тропам (для анализа слабых мест классом)
    out = {}
    for trop, code in bank.TROP_CODE.items():
        part = [a for a in answers if a["trop"] == trop]
        out[f"тема_{code}"] = (f"{sum(1 for a in part if a['ok'])}/{len(part)}"
                               if part else "")
    return out


def _weak_caption(answers: list[dict]) -> str | None:
    by_trop = {}
    for a in answers:
        s, m = by_trop.get(a["trop"], (0, 0))
        by_trop[a["trop"]] = (s + (1 if a["ok"] else 0), m + 1)
    weak = [(t, s, m) for t, (s, m) in sorted(by_trop.items()) if s < m]
    if not weak:
        return None
    return "Слабые места: " + "; ".join(
        f"{bank.THEME_NAMES[t]} ({s}/{m})" for t, s, m in weak)


def _mistakes_lines(wrong: list[dict]) -> list[str]:
    lines = []
    for a in wrong:
        given_part = "" if a["given"] == "—" else f", дано «{core.md_escape(a['given'])}»"
        right = set("".join(re.findall(r"[1-5]", a["right"])))
        opts = []
        for i, o in enumerate(a["options"], 1):
            mark = "✅ " if str(i) in right else ""
            opts.append(f"{mark}{i}) {o}")
        lines.append(
            f"- **Троп: {bank.THEME_NAMES[a['trop']]}** → верный ответ "
            f"**{a['right']}**{given_part}\n\n  " + "\n\n  ".join(opts)
            + "\n\n  " + bank.THEME_HINTS[a["trop"]])
    return lines


def finish() -> None:
    core.finish_attempt(CFG, unanswered_entry=_unanswered_entry,
                        mistakes_line=_mistakes_line, stat_columns=_stat_columns)


# ------------------------------------------------------------------ экран вопроса
def _render_ask(q: dict) -> None:
    st.markdown(bank.task_text_md(q), unsafe_allow_html=True)
    st.caption("Впиши номера верных ответов цифрами (2–3 цифры), например: 134")
    given = st.text_input("Ответ", placeholder=CFG["answer_placeholder"],
                          max_chars=CFG["answer_max_chars"], autocomplete="off")
    if st.button("Ответить", type="primary", use_container_width=True):
        if not given.strip():
            st.error(CFG["empty_answer_msg"])
        else:
            _record(q, given)


def _record(q: dict, given: str) -> None:
    ok = bank.check_answer(given, q["keys"])
    st.session_state.flush_msg = None  # статус досылки прошлой попытки уже неактуален
    st.session_state.answers.append({
        "trop": q["trop"],
        "options": q["options"],
        "given": given.strip(),
        "right": " / ".join(q["keys"]),
        "ok": ok,
    })
    st.session_state.feedback = {
        "ok": ok,
        "trop": q["trop"],
        "options": q["options"],
        "right": " / ".join(q["keys"]),
        "expl": bank.explain(q),
    }
    st.rerun()


def _render_feedback(fb: dict) -> None:
    if fb["ok"]:
        st.success("✅ Верно!")
    else:
        st.error("❌ Неверно.")
    right = set("".join(re.findall(r"[1-5]", fb["right"])))
    lines = []
    for i, o in enumerate(fb["options"], 1):
        mark = "✅ " if str(i) in right else ""
        lines.append(f"{mark}{i}) {o}")
    st.markdown(f"**Троп: {fb['trop']}.** **Верный ответ: {fb['right']}.**\n\n"
                + "\n\n".join(lines), unsafe_allow_html=True)
    core.next_button(finish)


def render_question() -> None:
    core.quiz_screen(CFG, _render_ask, _render_feedback, finish)


# ------------------------------------------------------------------ роутер
screens = {
    "theory": lambda: core.render_theory(CFG),
    "register": lambda: core.render_register(CFG),
    "quiz": render_question,
    "result": lambda: core.render_result(CFG, _weak_caption, _mistakes_lines),
    "admin": lambda: core.render_admin(CFG),
}
core.router(CFG, screens)
