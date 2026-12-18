"""Widoki treningu. Dane wyłącznie z trening.mock (patrz BACKEND_TODO.md)."""

from dataclasses import asdict

from django.shortcuts import render
from django.utils import timezone

from wspolne.utils import albo_404, dialog, renderuj, zapis_stub

from . import forms as f
from . import mock


def _post(request):
    return request.POST if request.method == "POST" else None


def _plan_z_typem(typ):
    # TODO(backend): trening.mock.get_week_plan()
    plan = mock.get_week_plan()
    return [d for d in plan if not typ or d.typ == typ]


def index(request):
    ok, slabe = mock.assess_progress()
    dzis = timezone.localdate().weekday()
    plan = mock.get_week_plan()
    return render(request, "trening/index.html", {
        "cel": mock.get_goal(), "dzis": plan[dzis], "plan": plan, "logi": mock.get_logs(limit=3),
        "postep_ok": ok, "slabe": slabe, "typy": mock.TYPY, "dni": mock.DNI,
    })


def cel(request):
    # TODO(backend): trening.mock.get_goal()
    c = mock.get_goal()
    form = f.CelForm(_post(request), initial=asdict(c))
    if request.method == "POST":
        return zapis_stub(request, form, tytul="Cel")
    return render(request, "trening/cel.html", {"cel": c, "form": form})


def regeneracja(request):
    form = f.RegeneracjaForm(_post(request), initial={"data": timezone.localdate()})
    if request.method == "POST":
        return zapis_stub(request, form, tytul="Regeneracja")
    # TODO(backend): trening.mock.get_recovery(dni)
    wpisy = mock.get_recovery(7)
    sredni_sen = sum(w.sen_h for w in wpisy) / len(wpisy) if wpisy else 0
    return render(request, "trening/regeneracja.html", {"wpisy": wpisy, "form": form, "sredni_sen": sredni_sen})


def plan(request):
    typ = request.GET.get("typ", "")
    if typ not in mock.TYPY:
        typ = ""
    ctx = {"plan": _plan_z_typem(typ), "typ": typ, "typy": mock.TYPY, "dni": mock.DNI}
    return renderuj(request, "trening/plan.html", "trening/partials/plan_lista.html", ctx)


def zmien_plan(request):
    ok, slabe = mock.assess_progress()
    form = f.ZmianaPlanuForm(_post(request))
    if request.method == "POST":
        return zapis_stub(request, form, tytul="Zmiana planu")
    return render(request, "trening/zmien_plan.html", {"form": form, "slabe": slabe, "plan": mock.get_week_plan(),
                                                       "typy": mock.TYPY, "dni": mock.DNI})


def log(request):
    typ = request.GET.get("typ", "")
    if typ not in mock.TYPY:
        typ = ""
    # TODO(backend): trening.mock.get_logs(typ, limit)
    ctx = {"logi": mock.get_logs(typ or None), "typ": typ, "typy": mock.TYPY}
    return renderuj(request, "trening/log.html", "trening/partials/log_lista.html", ctx)


def log_dodaj(request):
    dzis = timezone.localdate()
    form = f.LogForm(_post(request), initial={"data": dzis, "typ": mock.get_week_plan()[dzis.weekday()].typ
                                              if mock.get_week_plan()[dzis.weekday()].typ != "wolne" else "sila"})
    if request.method == "POST":
        return zapis_stub(request, form, tytul="Trening")
    return render(request, "trening/log_dodaj.html", {"form": form})


def log_wpis(request, id):
    # TODO(backend): trening.mock.get_log(id)
    wpis = albo_404(mock.get_log(id))
    return dialog(request, "trening/partials/log_wpis.html", {"l": wpis, "typy": mock.TYPY}, "Trening")


def pomiary(request):
    form = f.PomiarForm(_post(request), initial={"data": timezone.localdate()})
    if request.method == "POST":
        return zapis_stub(request, form, tytul="Pomiar")
    # TODO(backend): trening.mock.get_measurements(), get_progress()
    return render(request, "trening/pomiary.html", {"pomiary": mock.get_measurements(), "postep": mock.get_progress(),
                                                    "form": form})


def postep(request):
    # TODO(backend): trening.mock.assess_progress(), get_progress()
    ok, slabe = mock.assess_progress()
    return render(request, "trening/postep.html", {"ok": ok, "slabe": slabe, "postep": mock.get_progress()})
