/* SkyDraft AI v2.0 War Room Client — Strict DOM creation / XSS-safe */

(() => {
  "use strict";

  const state = {
    meta: null,
    bundle: null,
    roleFilter: "ALL",
    searchQuery: "",
  };

  const els = {
    dataSourceBadge: document.getElementById("dataSourceBadge"),
    datasetWindowBadge: document.getElementById("datasetWindowBadge"),
    auditChainBadge: document.getElementById("auditChainBadge"),
    exportBriefingBtn: document.getElementById("exportBriefingBtn"),
    refreshGridBtn: document.getElementById("refreshGridBtn"),
    errorBanner: document.getElementById("errorBanner"),
    errorText: document.getElementById("errorText"),
    dismissErrorBtn: document.getElementById("dismissErrorBtn"),
    blueTeamSelect: document.getElementById("blueTeamSelect"),
    redTeamSelect: document.getElementById("redTeamSelect"),
    formatSelect: document.getElementById("formatSelect"),
    modeSelect: document.getElementById("modeSelect"),
    newSeriesBtn: document.getElementById("newSeriesBtn"),
    demoGame2Btn: document.getElementById("demoGame2Btn"),
    blueTeamLabel: document.getElementById("blueTeamLabel"),
    redTeamLabel: document.getElementById("redTeamLabel"),
    blueScoreLabel: document.getElementById("blueScoreLabel"),
    redScoreLabel: document.getElementById("redScoreLabel"),
    gamePhaseLabel: document.getElementById("gamePhaseLabel"),
    activeTurnLabel: document.getElementById("activeTurnLabel"),
    blueWinProbLabel: document.getElementById("blueWinProbLabel"),
    blueWinProbFill: document.getElementById("blueWinProbFill"),
    redWinProbLabel: document.getElementById("redWinProbLabel"),
    applyTopRecBtn: document.getElementById("applyTopRecBtn"),
    undoBtn: document.getElementById("undoBtn"),
    blueBansList: document.getElementById("blueBansList"),
    redBansList: document.getElementById("redBansList"),
    bluePicksList: document.getElementById("bluePicksList"),
    redPicksList: document.getElementById("redPicksList"),
    completeGamePanel: document.getElementById("completeGamePanel"),
    swapSidesCheckbox: document.getElementById("swapSidesCheckbox"),
    blueWinBtn: document.getElementById("blueWinBtn"),
    redWinBtn: document.getElementById("redWinBtn"),
    champSearchInput: document.getElementById("champSearchInput"),
    roleFilters: document.getElementById("roleFilters"),
    championGrid: document.getElementById("championGrid"),
    lockoutCountBadge: document.getElementById("lockoutCountBadge"),
    fearlessVaultList: document.getElementById("fearlessVaultList"),
    equityBadge: document.getElementById("equityBadge"),
    equitySummaryBox: document.getElementById("equitySummaryBox"),
    fearlessShiftBox: document.getElementById("fearlessShiftBox"),
    verifierBadge: document.getElementById("verifierBadge"),
    depletionAlerts: document.getElementById("depletionAlerts"),
    recommendationsList: document.getElementById("recommendationsList"),
    provenanceCard: document.getElementById("provenanceCard"),
    provenanceBody: document.getElementById("provenanceBody"),
    closeProvenanceBtn: document.getElementById("closeProvenanceBtn"),
    runWhatIfBtn: document.getElementById("runWhatIfBtn"),
    whatIfOutput: document.getElementById("whatIfOutput"),
    macroComparison: document.getElementById("macroComparison"),
    latencyBadge: document.getElementById("latencyBadge"),
  };

  function clearNode(node) {
    while (node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function showError(msg) {
    els.errorText.textContent = msg;
    els.errorBanner.classList.remove("hidden");
  }

  function hideError() {
    els.errorBanner.classList.add("hidden");
    els.errorText.textContent = "";
  }

  async function apiJson(url, options) {
    const resp = await fetch(url, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
    const data = await resp.json().catch(() => ({ error: `HTTP ${resp.status}` }));
    if (!resp.ok) {
      throw new Error(data.error || `Request failed (${resp.status})`);
    }
    return data;
  }

  function renderTelemetryMeta(meta) {
    const isLive = meta.data_source === "GRID_LIVE";
    const isStarter = meta.data_source === "GRID_OFFICIAL_STARTER";
    if (isLive) {
      els.dataSourceBadge.textContent = `LIVE GRID GraphQL (${meta.series_count} series)`;
      els.dataSourceBadge.className = "badge badge-success";
    } else if (isStarter) {
      els.dataSourceBadge.textContent = `Official Cloud9 x GRID Data (${meta.series_count} LoL series)`;
      els.dataSourceBadge.className = "badge badge-success";
    } else {
      els.dataSourceBadge.textContent = `Offline Verified GRID Schema (${meta.series_count} series)`;
      els.dataSourceBadge.className = "badge badge-warn";
    }
    els.datasetWindowBadge.textContent = meta.dataset_window || "Window: --";
  }

  function populateTeamSelectors(teams) {
    const fallback = ["Cloud9 Kia", "Team Liquid", "FlyQuest", "T1", "Gen.G", "G2 Esports"];
    const list = teams && teams.length ? teams : fallback;
    clearNode(els.blueTeamSelect);
    clearNode(els.redTeamSelect);
    list.forEach((team) => {
      const optB = el("option", "", team);
      optB.value = team;
      const optR = el("option", "", team);
      optR.value = team;
      els.blueTeamSelect.appendChild(optB);
      els.redTeamSelect.appendChild(optR);
    });
    if (list.includes("Cloud9 Kia")) els.blueTeamSelect.value = "Cloud9 Kia";
    if (list.includes("Team Liquid")) els.redTeamSelect.value = "Team Liquid";
    else if (list.length > 1) els.redTeamSelect.value = list[1];
  }

  function renderRoleFilters() {
    const roles = ["ALL", "TOP", "JUNGLE", "MID", "BOT", "SUPPORT"];
    clearNode(els.roleFilters);
    roles.forEach((role) => {
      const btn = el("button", `role-btn ${state.roleFilter === role ? "active" : ""}`, role);
      btn.type = "button";
      btn.addEventListener("click", () => {
        state.roleFilter = role;
        renderRoleFilters();
        renderChampionGrid();
      });
      els.roleFilters.appendChild(btn);
    });
  }

  function renderDraftBoard(session) {
    els.blueTeamLabel.textContent = session.blue_team;
    els.redTeamLabel.textContent = session.red_team;
    els.blueScoreLabel.textContent = String(session.blue_series_wins);
    els.redScoreLabel.textContent = String(session.red_series_wins);
    els.gamePhaseLabel.textContent = `GAME ${session.current_game_number} · BO${session.format_bo} · ${session.mode.replace("_", " ")}`;

    if (session.is_series_over) {
      const winner = session.blue_series_wins > session.red_series_wins ? session.blue_team : session.red_team;
      els.activeTurnLabel.textContent = `Series Complete — Winner: ${winner}`;
    } else if (session.next_slot) {
      const s = session.next_slot;
      els.activeTurnLabel.textContent = `Step ${s.order}/20 · ${s.team} (${s.side}) — ${s.action_type} [${s.phase}]`;
    } else {
      els.activeTurnLabel.textContent = "Draft Complete (20/20) — Record Game Winner";
    }

    clearNode(els.blueBansList);
    clearNode(els.redBansList);
    for (let i = 0; i < 5; i += 1) {
      const bChamp = session.blue_bans[i];
      els.blueBansList.appendChild(el("div", `ban-slot ${bChamp ? "filled" : ""}`, bChamp || `B-Ban ${i + 1}`));
      const rChamp = session.red_bans[i];
      els.redBansList.appendChild(el("div", `ban-slot ${rChamp ? "filled" : ""}`, rChamp || `R-Ban ${i + 1}`));
    }

    clearNode(els.bluePicksList);
    clearNode(els.redPicksList);
    for (let i = 0; i < 5; i += 1) {
      const bPick = session.blue_picks[i];
      const bRow = el("div", `pick-slot ${bPick ? "blue-filled" : ""}`);
      bRow.appendChild(el("span", "mono-label", `B${i + 1}`));
      bRow.appendChild(el("strong", "", bPick || "Open Slot"));
      els.bluePicksList.appendChild(bRow);

      const rPick = session.red_picks[i];
      const rRow = el("div", `pick-slot ${rPick ? "red-filled" : ""}`);
      rRow.appendChild(el("span", "mono-label", `R${i + 1}`));
      rRow.appendChild(el("strong", "", rPick || "Open Slot"));
      els.redPicksList.appendChild(rRow);
    }

    const showComplete = session.is_current_game_draft_complete && !session.is_series_over;
    els.completeGamePanel.classList.toggle("hidden", !showComplete);
    els.undoBtn.disabled = session.current_actions.length === 0;
    els.applyTopRecBtn.disabled = !session.next_slot || session.is_series_over;
  }

  function renderFearlessVault(session) {
    const lockouts = session.fearless_lockouts || [];
    els.lockoutCountBadge.textContent = `${lockouts.length} Locked`;
    clearNode(els.fearlessVaultList);
    if (!lockouts.length) {
      els.fearlessVaultList.appendChild(
        el("span", "muted-note", "Vault empty in Game 1. Complete Game 1 (or click 'Load Game 2 Fearless Demo') to lock all 10 picked champions.")
      );
      return;
    }
    lockouts.forEach((rec) => {
      const chip = el("span", "vault-chip", `${rec.champion} · G${rec.origin_game} (${rec.picked_by_side})`);
      els.fearlessVaultList.appendChild(chip);
    });
  }

  function renderEquityAndSideAdvisor(council) {
    const eq = council.remaining_draft_equity;
    const adv = council.side_selection_advice;
    const flex = council.flex_ambiguity;
    if (!eq || !adv) return;

    els.equityBadge.textContent = `Edge: ${eq.advantage}`;
    clearNode(els.equitySummaryBox);

    const r1 = el("div", "equity-row");
    r1.appendChild(el("span", "blue-text", `BLUE ${eq.blue.team_name}`));
    r1.appendChild(
      el(
        "span",
        "stat-val",
        `Equity ${eq.blue.equity_score}/100 · Flex Amb: ${flex ? flex.blue_legal_assignments : 0}x`
      )
    );
    els.equitySummaryBox.appendChild(r1);

    const r2 = el("div", "equity-row");
    r2.appendChild(el("span", "red-text", `RED ${eq.red.team_name}`));
    r2.appendChild(
      el(
        "span",
        "stat-val",
        `Equity ${eq.red.equity_score}/100 · Flex Amb: ${flex ? flex.red_legal_assignments : 0}x`
      )
    );
    els.equitySummaryBox.appendChild(r2);

    const r3 = el("div", "equity-row");
    r3.appendChild(el("strong", "", `Next-Game Side Pick: ${adv.recommended_side_next_game}`));
    r3.appendChild(el("span", "mono-label", `B/R Delta: ${adv.blue_vs_red_wr_delta_pct >= 0 ? "+" : ""}${adv.blue_vs_red_wr_delta_pct}%`));
    els.equitySummaryBox.appendChild(r3);

    els.equitySummaryBox.appendChild(el("p", "muted-note", adv.rationale));

    // Render Live Draft Win-Rate Impact Meter
    const wr = council.live_winrate_impact;
    if (wr && els.blueWinProbLabel && els.redWinProbLabel && els.blueWinProbFill) {
      els.blueWinProbLabel.textContent = `Blue ${wr.blue_win_prob_pct}%`;
      els.redWinProbLabel.textContent = `Red ${wr.red_win_prob_pct}%`;
      els.blueWinProbFill.style.width = `${wr.blue_win_prob_pct}%`;
    }

    // Render Game 1-2 vs Game 3-5 Fearless Shift & How to Win insights
    const shift = council.fearless_shift_insights;
    if (shift && els.fearlessShiftBox) {
      clearNode(els.fearlessShiftBox);
      [
        { label: "BLUE", s: shift.blue, cls: "blue-text" },
        { label: "RED", s: shift.red, cls: "red-text" },
      ].forEach(({ label, s, cls }) => {
        const card = el("div", "macro-card");
        card.appendChild(
          el(
            "h3",
            cls,
            `${label} ${s.team_name} · G1–2: ${s.early_win_rate_pct}% (n=${s.early_games_count}) -> G3–5: ${s.late_win_rate_pct}% (n=${s.late_games_count})`
          )
        );
        card.appendChild(el("p", "agent-line", s.how_to_win));
        els.fearlessShiftBox.appendChild(card);
      });
    }
  }

  function renderChampionGrid() {
    clearNode(els.championGrid);
    if (!state.meta || !state.bundle) return;
    const session = state.bundle.session;
    const usedNow = new Set((session.current_actions || []).map((a) => a.champion));
    const fearlessLocked = new Set((session.fearless_lockouts || []).map((r) => r.champion));
    const nextSlot = session.next_slot;
    const q = state.searchQuery.trim().toLowerCase();

    const filtered = state.meta.champions.filter((c) => {
      if (state.roleFilter !== "ALL" && !c.roles.includes(state.roleFilter)) return false;
      if (q) {
        const hay = `${c.name} ${c.roles.join(" ")} ${c.archetype} ${c.damage_profile}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    if (!filtered.length) {
      els.championGrid.appendChild(el("p", "muted-note", "No champions match the current filter."));
      return;
    }

    filtered.forEach((c) => {
      const isUsed = usedNow.has(c.name);
      const isHardLocked = session.mode === "HARD_FEARLESS" && fearlessLocked.has(c.name);
      const isSoftLocked =
        session.mode === "SOFT_FEARLESS" &&
        nextSlot &&
        nextSlot.action_type === "PICK" &&
        (session.fearless_lockouts || []).some(
          (r) => r.champion === c.name && r.picked_by_team === nextSlot.team
        );
      const disabled = !nextSlot || session.is_series_over || isUsed || isHardLocked || isSoftLocked;

      const btn = el("button", `champ-btn ${isHardLocked || isSoftLocked ? "locked-fearless" : ""}`);
      btn.type = "button";
      btn.disabled = disabled;
      btn.appendChild(el("span", "champ-name", c.name));
      const statusTag = isHardLocked || isSoftLocked ? "LOCKED" : isUsed ? "USED" : c.roles.join("/");
      btn.appendChild(el("span", "champ-meta", `${statusTag} · ${c.damage_profile}`));
      btn.addEventListener("click", () => applyChampion(c.name));
      els.championGrid.appendChild(btn);
    });
  }

  async function inspectProvenance(seriesId, gameNumber) {
    hideError();
    try {
      const sid = encodeURIComponent(seriesId);
      const data = await apiJson(`/api/series/${sid}/games/${gameNumber}`, { method: "GET" });
      const g = data.game;
      clearNode(els.provenanceBody);
      els.provenanceBody.appendChild(
        el(
          "div",
          "mono-label",
          `${data.series_id} · Game ${g.game_number} · ${data.tournament_name} · Patch ${g.patch} · ${g.duration_min}m`
        )
      );

      [
        { label: "BLUE", t: g.blue, cls: "blue-text" },
        { label: "RED", t: g.red, cls: "red-text" },
      ].forEach(({ label, t, cls }) => {
        const box = el("div", "macro-card");
        box.appendChild(
          el("h3", cls, `${label}: ${t.team_name} (${t.won ? "WIN" : "LOSS"}) · K/D ${t.kills}/${t.deaths}`)
        );
        box.appendChild(
          el(
            "div",
            "mono-label",
            `GD@15: ${t.gold_diff_15 >= 0 ? "+" : ""}${t.gold_diff_15} · Grubs: ${t.voidgrubs} · Drakes: ${t.dragons} · Feats: ${t.secured_feats_of_strength ? "YES" : "NO"}`
          )
        );
        box.appendChild(el("p", "agent-line", `Picks: ${t.picks.join(", ")}`));
        box.appendChild(el("p", "agent-line", `Bans: ${t.bans.join(", ")}`));
        els.provenanceBody.appendChild(box);
      });

      els.provenanceCard.classList.remove("hidden");
    } catch (err) {
      showError(`Provenance lookup failed: ${err.message}`);
    }
  }

  function renderCouncil(council, auditChain) {
    els.latencyBadge.textContent = `${council.generated_ms} ms`;
    els.datasetWindowBadge.textContent = council.dataset_window || "Window: --";
    els.auditChainBadge.textContent = auditChain.valid
      ? `SHA-256 Chain: OK (${auditChain.entries})`
      : "SHA-256 Chain: TAMPERED";
    els.auditChainBadge.className = `badge ${auditChain.valid ? "badge-success" : "badge-danger"}`;

    els.verifierBadge.textContent = council.verifier_passed
      ? `Verifier PASS (0 illegal · ${council.rejected_hallucinations} dropped)`
      : "Verifier Alert";
    els.verifierBadge.className = `badge ${council.verifier_passed ? "badge-success" : "badge-danger"}`;

    clearNode(els.depletionAlerts);
    (council.depletion_alerts || []).forEach((txt) => {
      els.depletionAlerts.appendChild(el("div", "alert-item", txt));
    });

    clearNode(els.recommendationsList);
    const recs = council.recommendations || [];
    if (!recs.length) {
      els.recommendationsList.appendChild(
        el("p", "muted-note", "No active draft slot remaining. Record the game winner to advance to the next Fearless game.")
      );
      return;
    }

    recs.forEach((rec) => {
      const card = el("article", "rec-card");
      const top = el("div", "rec-top");
      const titleGroup = el("div", "rec-title-group");
      titleGroup.appendChild(el("span", `badge ${rec.action_type === "BAN" ? "badge-danger" : "badge-success"}`, rec.action_type));
      titleGroup.appendChild(el("span", "rec-champ", rec.champion));
      if (rec.target_role) {
        titleGroup.appendChild(el("span", "badge badge-neutral", rec.target_role));
      }
      titleGroup.appendChild(
        el(
          "span",
          "rec-score",
          `${rec.score}/100 · +${rec.winrate_delta_pct}% WR · Wilson ${rec.wilson_lower_pct}% (n=${rec.sample_size}) · ${rec.confidence}`
        )
      );
      top.appendChild(titleGroup);

      const useBtn = el("button", "btn btn-ghost btn-sm", `Apply ${rec.action_type}`);
      useBtn.type = "button";
      useBtn.addEventListener("click", () => applyChampion(rec.champion));
      top.appendChild(useBtn);
      card.appendChild(top);

      if (rec.flex_opportunity_warning) {
        card.appendChild(el("p", "flex-warn-line", rec.flex_opportunity_warning));
      }

      const p1 = el("p", "agent-line");
      p1.appendChild(el("span", "agent-tag", "[POOL SCOUT]"));
      p1.appendChild(document.createTextNode(rec.pool_scout_note));
      card.appendChild(p1);

      const p2 = el("p", "agent-line");
      p2.appendChild(el("span", "agent-tag", "[MACRO TEMPO]"));
      p2.appendChild(document.createTextNode(rec.macro_tempo_note));
      card.appendChild(p2);

      const p3 = el("p", "agent-line");
      p3.appendChild(el("span", "agent-tag", "[VERIFIER]"));
      p3.appendChild(document.createTextNode(rec.skeptic_note));
      card.appendChild(p3);

      if (rec.verified_citations && rec.verified_citations.length) {
        const citBox = el("div", "citation-list");
        rec.verified_citations.forEach((cit) => {
          const btn = el(
            "button",
            "citation-btn",
            `GRID[${cit.series_id} · G${cit.game_number}] ${cit.detail}`
          );
          btn.type = "button";
          btn.addEventListener("click", () => inspectProvenance(cit.series_id, cit.game_number));
          citBox.appendChild(btn);
        });
        card.appendChild(citBox);
      }

      els.recommendationsList.appendChild(card);
    });
  }

  function renderMacroComparison(matchup) {
    clearNode(els.macroComparison);
    if (!matchup) return;
    [
      { label: "BLUE", data: matchup.blue, cls: "blue-text" },
      { label: "RED", data: matchup.red, cls: "red-text" },
    ].forEach(({ label, data, cls }) => {
      const box = el("div", "macro-card");
      box.appendChild(el("h3", cls, `${label}: ${data.team_name}`));
      const metrics = [
        ["Verified Record", `${data.wins}W/${data.games_played}G (${data.win_rate_pct}%)`],
        ["Wilson Lower Bound", `${data.wilson_lower_pct}%`],
        ["2026 Feats of Strength", `${data.feats_of_strength_rate_pct}%`],
        ["Blue / Red WR", `${data.blue_win_rate_pct}% / ${data.red_win_rate_pct}%`],
        ["Avg GD@15", `${data.avg_gold_diff_15 >= 0 ? "+" : ""}${data.avg_gold_diff_15}`],
        ["Avg Grubs / Drakes", `${data.avg_voidgrubs} / ${data.avg_dragons}`],
        ["First Tower", `${data.first_tower_rate_pct}%`],
        ["Flex Picks", data.flex_champions.slice(0, 4).join(", ") || "None"],
      ];
      metrics.forEach(([k, v]) => {
        const row = el("div", "stat-row");
        row.appendChild(el("span", "muted-note", k));
        row.appendChild(el("span", "stat-val", v));
        box.appendChild(row);
      });
      els.macroComparison.appendChild(box);
    });
  }

  function renderWhatIfIdle() {
    clearNode(els.whatIfOutput);
    els.whatIfOutput.textContent = "Click 'Simulate Top 2' to project role-pool depletion across the next two draft slots.";
  }

  function renderAll() {
    if (!state.bundle) return;
    renderDraftBoard(state.bundle.session);
    renderFearlessVault(state.bundle.session);
    renderEquityAndSideAdvisor(state.bundle.council);
    renderChampionGrid();
    renderCouncil(state.bundle.council, state.bundle.audit_chain);
    renderMacroComparison(state.bundle.council.macro_matchup);
  }

  async function createSession(presetGame2) {
    hideError();
    els.provenanceCard.classList.add("hidden");
    try {
      const bundle = await apiJson("/api/sessions", {
        method: "POST",
        body: JSON.stringify({
          blue_team: els.blueTeamSelect.value || "Cloud9 Kia",
          red_team: els.redTeamSelect.value || "Team Liquid",
          format_bo: Number(els.formatSelect.value || "5"),
          mode: els.modeSelect.value || "HARD_FEARLESS",
          preset_game2_demo: Boolean(presetGame2),
        }),
      });
      state.bundle = bundle;
      renderWhatIfIdle();
      renderAll();
    } catch (err) {
      showError(err.message);
    }
  }

  async function applyChampion(champion) {
    if (!state.bundle) return;
    hideError();
    try {
      const sid = encodeURIComponent(state.bundle.session.session_id);
      state.bundle = await apiJson(`/api/sessions/${sid}/action`, {
        method: "POST",
        body: JSON.stringify({ champion }),
      });
      renderAll();
    } catch (err) {
      showError(err.message);
    }
  }

  async function undoAction() {
    if (!state.bundle) return;
    hideError();
    try {
      const sid = encodeURIComponent(state.bundle.session.session_id);
      state.bundle = await apiJson(`/api/sessions/${sid}/undo`, { method: "POST", body: "{}" });
      renderAll();
    } catch (err) {
      showError(err.message);
    }
  }

  async function completeGame(winnerSide) {
    if (!state.bundle) return;
    hideError();
    try {
      const sid = encodeURIComponent(state.bundle.session.session_id);
      const swapSides = Boolean(els.swapSidesCheckbox && els.swapSidesCheckbox.checked);
      state.bundle = await apiJson(`/api/sessions/${sid}/complete-game`, {
        method: "POST",
        body: JSON.stringify({ winner_side: winnerSide, swap_sides: swapSides }),
      });
      renderWhatIfIdle();
      renderAll();
    } catch (err) {
      showError(err.message);
    }
  }

  async function runWhatIf() {
    if (!state.bundle) return;
    const recs = state.bundle.council.recommendations || [];
    if (!recs.length) {
      showError("No open draft slots to simulate.");
      return;
    }
    hideError();
    try {
      const sid = encodeURIComponent(state.bundle.session.session_id);
      const picks = recs.slice(0, 2).map((r) => r.champion);
      const res = await apiJson(`/api/sessions/${sid}/what-if`, {
        method: "POST",
        body: JSON.stringify({ champions: picks }),
      });
      const sim = res.simulation;
      clearNode(els.whatIfOutput);
      const steps = sim.applied_steps.map((s) => `#${s.order} ${s.side} ${s.action_type}: ${s.champion}`).join(" -> ");
      els.whatIfOutput.appendChild(el("div", "", `Simulated: ${steps}`));
      const bDelta = Object.entries(sim.remaining_blue_by_role)
        .map(([r, cnt]) => `${r}:${cnt} (${sim.blue_pool_delta[r]})`)
        .join(" | ");
      els.whatIfOutput.appendChild(el("div", "", `Blue Legal Pool: ${bDelta}`));
      const rDelta = Object.entries(sim.remaining_red_by_role)
        .map(([r, cnt]) => `${r}:${cnt} (${sim.red_pool_delta[r]})`)
        .join(" | ");
      els.whatIfOutput.appendChild(el("div", "", `Red Legal Pool:  ${rDelta}`));
    } catch (err) {
      showError(err.message);
    }
  }

  function exportBriefing() {
    if (!state.bundle) return;
    const sid = encodeURIComponent(state.bundle.session.session_id);
    window.location.assign(`/api/sessions/${sid}/briefing.md`);
  }

  async function refreshGrid() {
    hideError();
    els.refreshGridBtn.disabled = true;
    try {
      const res = await apiJson("/api/grid/refresh", {
        method: "POST",
        body: JSON.stringify({ prefer_live: true }),
      });
      state.meta.data_source = res.data_source;
      state.meta.dataset_window = res.dataset_window;
      state.meta.series_count = res.series_count;
      renderTelemetryMeta(state.meta);
      if (state.bundle) {
        const sid = encodeURIComponent(state.bundle.session.session_id);
        state.bundle = await apiJson(`/api/sessions/${sid}`, { method: "GET" });
        renderAll();
      }
    } catch (err) {
      showError(err.message);
    } finally {
      els.refreshGridBtn.disabled = false;
    }
  }

  function wireEvents() {
    els.dismissErrorBtn.addEventListener("click", hideError);
    els.closeProvenanceBtn.addEventListener("click", () => els.provenanceCard.classList.add("hidden"));
    els.newSeriesBtn.addEventListener("click", () => createSession(false));
    els.demoGame2Btn.addEventListener("click", () => createSession(true));
    els.undoBtn.addEventListener("click", undoAction);
    els.blueWinBtn.addEventListener("click", () => completeGame("BLUE"));
    els.redWinBtn.addEventListener("click", () => completeGame("RED"));
    els.runWhatIfBtn.addEventListener("click", runWhatIf);
    els.exportBriefingBtn.addEventListener("click", exportBriefing);
    els.refreshGridBtn.addEventListener("click", refreshGrid);
    els.applyTopRecBtn.addEventListener("click", () => {
      const top = state.bundle && state.bundle.council.recommendations && state.bundle.council.recommendations[0];
      if (top) applyChampion(top.champion);
    });
    els.champSearchInput.addEventListener("input", (e) => {
      state.searchQuery = e.target.value || "";
      renderChampionGrid();
    });
  }

  async function boot() {
    wireEvents();
    renderRoleFilters();
    renderWhatIfIdle();
    try {
      state.meta = await apiJson("/api/meta", { method: "GET" });
      renderTelemetryMeta(state.meta);
      populateTeamSelectors(state.meta.teams);
      await createSession(true);
    } catch (err) {
      showError(`Failed to boot War Room: ${err.message}`);
    }
  }

  boot();
})();
