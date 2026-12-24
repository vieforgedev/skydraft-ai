/* SkyDraft AI v3.0 — Hextech 10-Player Conditional War Room Client (Zero XSS Sinks) */

(() => {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const ROLES = ["TOP", "JUNGLE", "MID", "BOT", "SUPPORT"];

  const state = {
    meta: null,
    bundle: null,
    roleFilter: "ALL",
    searchQuery: "",
    activeTab: "council",
    timerSec: 30,
    timerHandle: null,
    autoEnemyBusy: false,
    scoutGroupFilter: "ALL",
    champMap: new Map(),
  };

  const els = {
    dataSourceBadge: document.getElementById("dataSourceBadge"),
    datasetWindowBadge: document.getElementById("datasetWindowBadge"),
    auditChainBadge: document.getElementById("auditChainBadge"),
    exportBriefingBtn: document.getElementById("exportBriefingBtn"),
    exportJsonBtn: document.getElementById("exportJsonBtn"),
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
    demoMidDraftBtn: document.getElementById("demoMidDraftBtn"),
    autoEnemyToggle: document.getElementById("autoEnemyToggle"),
    blueTeamLabel: document.getElementById("blueTeamLabel"),
    redTeamLabel: document.getElementById("redTeamLabel"),
    blueCompMini: document.getElementById("blueCompMini"),
    redCompMini: document.getElementById("redCompMini"),
    blueScoreLabel: document.getElementById("blueScoreLabel"),
    redScoreLabel: document.getElementById("redScoreLabel"),
    gamePhaseLabel: document.getElementById("gamePhaseLabel"),
    stageTimerValue: document.getElementById("stageTimerValue"),
    timerToggleBtn: document.getElementById("timerToggleBtn"),
    timerResetBtn: document.getElementById("timerResetBtn"),
    activeTurnLabel: document.getElementById("activeTurnLabel"),
    blueWinProbLabel: document.getElementById("blueWinProbLabel"),
    blueWinProbFill: document.getElementById("blueWinProbFill"),
    redWinProbLabel: document.getElementById("redWinProbLabel"),
    winProbMetaLine: document.getElementById("winProbMetaLine"),
    blueFlexBadge: document.getElementById("blueFlexBadge"),
    redFlexBadge: document.getElementById("redFlexBadge"),
    blueBansList: document.getElementById("blueBansList"),
    redBansList: document.getElementById("redBansList"),
    bluePicksList: document.getElementById("bluePicksList"),
    redPicksList: document.getElementById("redPicksList"),
    pruningStepsBadge: document.getElementById("pruningStepsBadge"),
    exploitPills: document.getElementById("exploitPills"),
    applyTopRecBtn: document.getElementById("applyTopRecBtn"),
    autoStepBtn: document.getElementById("autoStepBtn"),
    undoBtn: document.getElementById("undoBtn"),
    quickRecStrip: document.getElementById("quickRecStrip"),
    completeGamePanel: document.getElementById("completeGamePanel"),
    swapSidesCheckbox: document.getElementById("swapSidesCheckbox"),
    blueWinBtn: document.getElementById("blueWinBtn"),
    redWinBtn: document.getElementById("redWinBtn"),
    champSearchInput: document.getElementById("champSearchInput"),
    roleFilters: document.getElementById("roleFilters"),
    championGrid: document.getElementById("championGrid"),
    lockoutCountBadge: document.getElementById("lockoutCountBadge"),
    verifierBadge: document.getElementById("verifierBadge"),
    depletionAlerts: document.getElementById("depletionAlerts"),
    recommendationsList: document.getElementById("recommendationsList"),
    latencyBadge: document.getElementById("latencyBadge"),
    calibratedEvalCard: document.getElementById("calibratedEvalCard"),
    winProbFactorsList: document.getElementById("winProbFactorsList"),
    provenanceCard: document.getElementById("provenanceCard"),
    provenanceBody: document.getElementById("provenanceBody"),
    closeProvenanceBtn: document.getElementById("closeProvenanceBtn"),
    saveRostersBtn: document.getElementById("saveRostersBtn"),
    c9ChallengersNote: document.getElementById("c9ChallengersNote"),
    c9PresetButtons: document.getElementById("c9PresetButtons"),
    scoutGroupFilters: document.getElementById("scoutGroupFilters"),
    c9ScoutingPoolGrid: document.getElementById("c9ScoutingPoolGrid"),
    blueRosterEditor: document.getElementById("blueRosterEditor"),
    redRosterEditor: document.getElementById("redRosterEditor"),
    vaultSummaryMeta: document.getElementById("vaultSummaryMeta"),
    fearlessVaultList: document.getElementById("fearlessVaultList"),
    compRadarContainer: document.getElementById("compRadarContainer"),
    powerCurveStrip: document.getElementById("powerCurveStrip"),
    vulnerabilitiesGrid: document.getElementById("vulnerabilitiesGrid"),
    jungleBlueprintBox: document.getElementById("jungleBlueprintBox"),
    fearlessShiftBox: document.getElementById("fearlessShiftBox"),
    runWhatIfBtn: document.getElementById("runWhatIfBtn"),
    whatIfOutput: document.getElementById("whatIfOutput"),
    equityBadge: document.getElementById("equityBadge"),
    equitySummaryBox: document.getElementById("equitySummaryBox"),
    macroComparison: document.getElementById("macroComparison"),
  };

  function clearNode(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function svgEl(tag, attrs) {
    const node = document.createElementNS(SVG_NS, tag);
    Object.entries(attrs || {}).forEach(([k, v]) => node.setAttribute(k, String(v)));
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

  function portraitUrl(champName) {
    if (!state.meta || !champName) return "";
    const spec = state.champMap.get(champName);
    const key = spec && spec.ddragon_key ? spec.ddragon_key : champName.replace(/[^A-Za-z0-9]/g, "");
    return `https://ddragon.leagueoflegends.com/cdn/${state.meta.ddragon_version || "16.24.1"}/img/champion/${key}.png`;
  }

  function makePortraitBox(champName, placeholderText) {
    const box = el("div", "champ-portrait");
    const fallback = champName ? champName.slice(0, 2).toUpperCase() : (placeholderText || "?");
    box.appendChild(el("span", "", fallback));
    if (champName) {
      const img = document.createElement("img");
      img.src = portraitUrl(champName);
      img.alt = champName;
      img.loading = "lazy";
      img.addEventListener("error", () => {
        img.remove();
      });
      box.appendChild(img);
    }
    return box;
  }

  async function apiJson(url, options) {
    const resp = await fetch(url, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
    const data = await resp.json().catch(() => ({ error: `HTTP ${resp.status}` }));
    if (!resp.ok) throw new Error(data.error || `HTTP ${resp.status}`);
    return data;
  }

  /* 30-Second Stage Timer */
  function renderTimer() {
    els.stageTimerValue.textContent = `${state.timerSec}s`;
    els.stageTimerValue.classList.toggle("urgent", state.timerSec <= 9);
    els.timerToggleBtn.textContent = state.timerHandle ? "Pause" : "Start";
  }

  function resetTimer() {
    state.timerSec = 30;
    renderTimer();
  }

  function toggleTimer() {
    if (state.timerHandle) {
      clearInterval(state.timerHandle);
      state.timerHandle = null;
    } else {
      state.timerHandle = setInterval(() => {
        if (state.timerSec > 0) {
          state.timerSec -= 1;
          renderTimer();
        }
      }, 1000);
    }
    renderTimer();
  }

  /* Tabs */
  function switchTab(tabId) {
    state.activeTab = tabId;
    document.querySelectorAll(".deck-tab").forEach((btn) => {
      const isAct = btn.dataset.tab === tabId;
      btn.classList.toggle("active", isAct);
      btn.setAttribute("aria-selected", isAct ? "true" : "false");
    });
    document.querySelectorAll(".tab-pane").forEach((pane) => {
      pane.classList.toggle("active", pane.id === `tab-${tabId}`);
    });
  }

  function renderTelemetryMeta(meta) {
    if (meta.data_source === "GRID_LIVE") {
      els.dataSourceBadge.textContent = `LIVE GRID (${meta.series_count} series)`;
      els.dataSourceBadge.className = "hex-badge badge-success";
    } else if (meta.data_source === "GRID_OFFICIAL_STARTER") {
      els.dataSourceBadge.textContent = `Cloud9 x GRID (${meta.series_count} series)`;
      els.dataSourceBadge.className = "hex-badge badge-success";
    } else {
      els.dataSourceBadge.textContent = `Verified GRID Schema (${meta.series_count} series)`;
      els.dataSourceBadge.className = "hex-badge badge-warn";
    }
    els.datasetWindowBadge.textContent = meta.dataset_window || "Window: --";
  }

  function populateTeamSelectors(teams) {
    const list = teams && teams.length ? teams : ["Cloud9 Kia", "Team Liquid", "FlyQuest", "T1", "Gen.G", "G2 Esports"];
    clearNode(els.blueTeamSelect);
    clearNode(els.redTeamSelect);
    list.forEach((t) => {
      const ob = el("option", "", t);
      ob.value = t;
      const or = el("option", "", t);
      or.value = t;
      els.blueTeamSelect.appendChild(ob);
      els.redTeamSelect.appendChild(or);
    });
    if (list.includes("Cloud9 Kia")) els.blueTeamSelect.value = "Cloud9 Kia";
    if (list.includes("Team Liquid")) els.redTeamSelect.value = "Team Liquid";
    else if (list.length > 1) els.redTeamSelect.value = list[1];
  }

  function renderRoleFilters() {
    const roles = ["ALL", ...ROLES];
    clearNode(els.roleFilters);
    roles.forEach((role) => {
      const btn = el("button", `role-btn ${state.roleFilter === role ? "active" : ""}`, role === "JUNGLE" ? "JGL" : role === "SUPPORT" ? "SUP" : role);
      btn.type = "button";
      btn.addEventListener("click", () => {
        state.roleFilter = role;
        renderRoleFilters();
        renderChampionGrid();
      });
      els.roleFilters.appendChild(btn);
    });
  }

  function renderBanStrip(container, bans, side, nextSlot) {
    clearNode(container);
    for (let i = 0; i < 5; i += 1) {
      const champ = bans[i];
      const isNext = nextSlot && nextSlot.side === side && nextSlot.action_type === "BAN" && i === bans.length;
      const slot = el("div", `ban-slot ${champ ? "filled" : ""} ${isNext ? "active-slot" : ""}`);
      if (champ) {
        const img = document.createElement("img");
        img.src = portraitUrl(champ);
        img.alt = champ;
        img.loading = "lazy";
        img.addEventListener("error", () => img.remove());
        slot.appendChild(img);
        slot.appendChild(el("span", "ban-abbr", champ.slice(0, 4).toUpperCase()));
        slot.title = `Banned: ${champ}`;
      } else {
        slot.textContent = `${side[0]}B${i + 1}`;
      }
      container.appendChild(slot);
    }
  }

  function renderPickWing(container, picks, side, nextSlot, playerRows) {
    clearNode(container);
    const byChamp = new Map();
    const openPlayers = [];
    (playerRows || []).forEach((p) => {
      if (p.locked_champion) byChamp.set(p.locked_champion, p);
      else openPlayers.push(p);
    });
    let openIdx = 0;

    for (let i = 0; i < 5; i += 1) {
      const champ = picks[i];
      const isNext = nextSlot && nextSlot.side === side && nextSlot.action_type === "PICK" && i === picks.length;
      const card = el("div", `pick-slot ${champ ? "filled" : ""} ${isNext ? "active-slot" : ""}`);
      const pInfo = champ ? byChamp.get(champ) : openPlayers[openIdx++];

      card.appendChild(makePortraitBox(champ, `${side[0]}${i + 1}`));
      const info = el("div", "pick-info");
      const top = el("div", "pick-top-line");
      top.appendChild(el("span", "pick-champ-name", champ || (isNext ? "LOCKING NOW..." : `Open Slot ${side[0]}${i + 1}`)));
      const fitCode = pInfo ? pInfo.pool_fit : "OPEN";
      const fitLabel = fitCode === "SIGNATURE" ? "SIG" : fitCode === "COMFORT" ? "COMFORT" : fitCode === "OFF_POOL" ? "OFF-POOL" : "OPEN";
      top.appendChild(el("span", `fit-pill fit-${fitCode}`, fitLabel));
      info.appendChild(top);

      const pLine = el("div", "pick-player-line");
      if (pInfo) {
        const leftTxt = `${pInfo.role} · ${pInfo.player_name}`;
        const rightTxt = champ && pInfo.games_on_pick > 0
          ? `${pInfo.wins_on_pick}W/${pInfo.games_on_pick}G`
          : `${(pInfo.available_comfort || []).length} open`;
        pLine.appendChild(el("span", "", leftTxt));
        pLine.appendChild(el("span", "mono-micro", rightTxt));
      } else {
        pLine.appendChild(el("span", "", `Slot ${side[0]}${i + 1}`));
      }
      info.appendChild(pLine);
      card.appendChild(info);
      container.appendChild(card);
    }
  }

  function renderStageAndBoard(session, council) {
    els.blueTeamLabel.textContent = session.blue_team;
    els.redTeamLabel.textContent = session.red_team;
    els.blueScoreLabel.textContent = String(session.blue_series_wins);
    els.redScoreLabel.textContent = String(session.red_series_wins);
    els.gamePhaseLabel.textContent = `GAME ${session.current_game_number} · BO${session.format_bo} · ${session.mode.replace("_", " ")}`;

    const bComp = council.comp_diagnostics && council.comp_diagnostics.blue;
    const rComp = council.comp_diagnostics && council.comp_diagnostics.red;
    if (bComp) {
      const d = bComp.damage_split;
      els.blueCompMini.textContent = `AD ${d.ad_pct}% · AP ${d.ap_pct}% · TANK ${d.tank_pct}%`;
    }
    if (rComp) {
      const d = rComp.damage_split;
      els.redCompMini.textContent = `AD ${d.ad_pct}% · AP ${d.ap_pct}% · TANK ${d.tank_pct}%`;
    }

    const fa = council.flex_ambiguity || {};
    els.blueFlexBadge.textContent = `Flex: ${fa.blue_legal_assignments || 0} paths`;
    els.redFlexBadge.textContent = `Flex: ${fa.red_legal_assignments || 0} paths`;

    const wb = council.win_probability_breakdown || council.live_winrate_impact || {};
    const bPct = wb.blue_win_prob_pct !== undefined ? wb.blue_win_prob_pct : 50;
    const rPct = wb.red_win_prob_pct !== undefined ? wb.red_win_prob_pct : 50;
    const sigma = wb.sigma_pct !== undefined ? Number(wb.sigma_pct).toFixed(1) : "0.0";
    els.blueWinProbLabel.textContent = `${bPct}%`;
    els.redWinProbLabel.textContent = `${rPct}%`;
    els.blueWinProbFill.style.width = `${bPct}%`;
    if (els.winProbMetaLine) {
      const cal = council.calibrated_eval || {};
      const cv4 = (cal.cv_5fold && cal.cv_5fold.v4_calibrated) || {};
      const brierStr = cv4.brier !== undefined ? cv4.brier.toFixed(4) : "--";
      const aucStr = cv4.auc !== undefined ? cv4.auc.toFixed(3) : "--";
      const r5Risk = wb.r5_counter_risk_pct !== undefined ? Number(wb.r5_counter_risk_pct).toFixed(1) : "0.0";
      els.winProbMetaLine.textContent = `E[P(Blue)] ${bPct}% ± ${sigma}% (${wb.p10_pct ?? bPct}–${wb.p90_pct ?? bPct}%) · R5 Risk -${r5Risk}% · CV Brier ${brierStr} · AUC ${aucStr}`;
    }

    const nextSlot = session.next_slot;
    if (session.is_series_over) {
      const winner = session.blue_series_wins > session.red_series_wins ? session.blue_team : session.red_team;
      els.activeTurnLabel.textContent = `SERIES COMPLETE — WINNER: ${winner}`;
    } else if (nextSlot) {
      const lockedTotal = (session.blue_picks || []).length + (session.red_picks || []).length;
      els.activeTurnLabel.textContent = `STEP ${nextSlot.order}/20 · ${nextSlot.team} (${nextSlot.side}) ${nextSlot.action_type} [${nextSlot.phase}] · ${lockedTotal}/10 LOCKED`;
    } else {
      els.activeTurnLabel.textContent = `GAME ${session.current_game_number} DRAFT COMPLETE (20/20)`;
    }

    const tp = council.ten_player_analysis || {};
    renderBanStrip(els.blueBansList, session.blue_bans, "BLUE", nextSlot);
    renderBanStrip(els.redBansList, session.red_bans, "RED", nextSlot);
    renderPickWing(els.bluePicksList, session.blue_picks, "BLUE", nextSlot, tp.blue_players);
    renderPickWing(els.redPicksList, session.red_picks, "RED", nextSlot, tp.red_players);

    els.completeGamePanel.classList.toggle("hidden", !session.is_current_game_draft_complete || session.is_series_over);
    els.undoBtn.disabled = !session.current_actions || session.current_actions.length === 0;
    els.applyTopRecBtn.disabled = !council.recommendations || council.recommendations.length === 0;
    els.autoStepBtn.disabled = els.applyTopRecBtn.disabled;
  }

  function renderPruningAndQuickRecs(council) {
    const funnel = council.search_space_funnel || {};
    const openRoles = (funnel.open_roles_target || []).join("/") || "DONE";
    els.pruningStepsBadge.textContent = `${funnel.catalog_total || 173} -> ${funnel.after_fearless_and_bans || 0} legal -> ${funnel.role_legal_candidates || 0} open (${openRoles}) -> ${funnel.weakness_targeted_candidates || 0} exploits`;

    clearNode(els.exploitPills);
    const exploits = funnel.active_exploits || [];
    if (!exploits.length) {
      els.exploitPills.appendChild(el("span", "mono-micro", funnel.pruning_summary || "Select picks to expose enemy comp flaws."));
    } else {
      exploits.forEach((ex) => {
        els.exploitPills.appendChild(el("span", "exploit-pill", ex));
      });
    }

    clearNode(els.quickRecStrip);
    const recs = (council.recommendations || []).slice(0, 3);
    if (!recs.length) {
      els.quickRecStrip.appendChild(el("span", "mono-micro", "Draft complete — commit game winner to advance Fearless series."));
      return;
    }
    recs.forEach((rec, idx) => {
      const btn = el("button", "quick-rec-card");
      btn.type = "button";
      btn.appendChild(makePortraitBox(rec.champion));
      const body = el("div", "quick-rec-body");
      body.appendChild(el("div", "quick-rec-title", `#${idx + 1} ${rec.action_type} ${rec.champion}`));
      body.appendChild(el("div", "quick-rec-meta", `${rec.target_role || "FLEX"} · ${rec.score}/100 · +${rec.winrate_delta_pct}% WR`));
      btn.appendChild(body);
      btn.addEventListener("click", () => submitAction(rec.champion, rec.target_role));
      els.quickRecStrip.appendChild(btn);
    });
  }

  function renderChampionGrid() {
    if (!state.meta || !state.bundle) return;
    const { session, council } = state.bundle;
    const nextSlot = session.next_slot;
    const usedSet = new Set((session.current_actions || []).map((a) => a.champion));
    const lockMap = new Map();
    (session.fearless_lockouts || []).forEach((r) => {
      if (session.mode === "HARD_FEARLESS" || (nextSlot && r.picked_by_team === nextSlot.team)) {
        lockMap.set(r.champion, `G${r.origin_game}`);
      }
    });
    const topRecSet = new Set((council.recommendations || []).slice(0, 3).map((r) => r.champion));
    const q = state.searchQuery.trim().toLowerCase();

    clearNode(els.championGrid);
    state.meta.champions.forEach((c) => {
      if (state.roleFilter !== "ALL" && !c.roles.includes(state.roleFilter)) return;
      const hay = `${c.name} ${c.roles.join(" ")} ${c.archetype} ${c.damage_profile}`.toLowerCase();
      if (q && !hay.includes(q)) return;

      const isUsed = usedSet.has(c.name);
      const lockedGame = lockMap.get(c.name);
      const disabled = !nextSlot || session.is_series_over || isUsed || Boolean(lockedGame && (session.mode === "HARD_FEARLESS" || nextSlot.action_type === "PICK"));

      const tile = el("button", `champ-tile ${topRecSet.has(c.name) && !disabled ? "recommended-tile" : ""}`);
      tile.type = "button";
      tile.disabled = disabled;
      tile.appendChild(makePortraitBox(c.name));
      tile.appendChild(el("span", "champ-tile-name", c.name));
      tile.appendChild(el("span", "champ-tile-sub", `${c.damage_profile} · ${c.roles[0].slice(0, 3)}`));
      if (lockedGame) {
        tile.appendChild(el("span", "tile-lock-tag", lockedGame));
      } else if (isUsed) {
        tile.appendChild(el("span", "tile-lock-tag", "USED"));
      }
      tile.addEventListener("click", () => submitAction(c.name, c.roles[0]));
      els.championGrid.appendChild(tile);
    });
  }

  function renderCouncilTab(council) {
    els.verifierBadge.textContent = council.verifier_passed
      ? `Verifier PASS (0 illegal · ${council.rejected_hallucinations} dropped)`
      : `Verifier Alert (${council.rejected_hallucinations} dropped)`;
    els.verifierBadge.className = `hex-badge ${council.verifier_passed ? "badge-success" : "badge-danger"}`;
    els.latencyBadge.textContent = `${council.generated_ms} ms`;

    clearNode(els.depletionAlerts);
    (council.depletion_alerts || []).forEach((msg) => {
      els.depletionAlerts.appendChild(el("div", "alert-item", msg));
    });

    clearNode(els.recommendationsList);
    const recs = council.recommendations || [];
    if (!recs.length) {
      els.recommendationsList.appendChild(el("p", "muted-note", "Draft complete — advance to next game."));
    } else {
      recs.forEach((rec) => {
        const card = el("article", "rec-card");
        const head = el("div", "rec-card-head");
        const tg = el("div", "rec-title-group");
        tg.appendChild(el("span", `side-tag ${rec.action_type === "BAN" ? "red" : "blue"}`, rec.action_type));
        tg.appendChild(el("strong", "", rec.champion));
        tg.appendChild(el("span", "mono-micro", rec.target_role || "FLEX"));
        tg.appendChild(el("span", "rec-score", `${rec.score}/100 · +${rec.winrate_delta_pct}% WR · Wilson ${rec.wilson_lower_pct}% (n=${rec.sample_size})`));
        head.appendChild(tg);
        const applyBtn = el("button", "hex-btn hex-btn-gold btn-sm", `Apply ${rec.action_type}`);
        applyBtn.type = "button";
        applyBtn.addEventListener("click", () => submitAction(rec.champion, rec.target_role));
        head.appendChild(applyBtn);
        card.appendChild(head);

        card.appendChild(el("p", "rec-note", `[POOL SCOUT] ${rec.pool_scout_note}`));
        card.appendChild(el("p", "rec-note", `[MACRO & EXPLOIT] ${rec.macro_tempo_note}`));
        card.appendChild(el("p", "rec-note", `[VERIFIER] ${rec.skeptic_note}`));

        if (rec.verified_citations && rec.verified_citations.length) {
          const cRow = el("div", "rec-citations");
          rec.verified_citations.forEach((cit) => {
            const cBtn = el("button", "citation-btn", `GRID[${cit.series_id} · G${cit.game_number}] ${cit.detail}`);
            cBtn.type = "button";
            cBtn.addEventListener("click", () => inspectGridGame(cit.series_id, cit.game_number));
            cRow.appendChild(cBtn);
          });
          card.appendChild(cRow);
        }
        els.recommendationsList.appendChild(card);
      });
    }

    if (els.calibratedEvalCard) {
      clearNode(els.calibratedEvalCard);
      const cal = council.calibrated_eval || {};
      const wb = council.win_probability_breakdown || {};
      const cv = cal.cv_5fold || {};
      const v4 = cv.v4_calibrated || {};
      const ts = (cal.time_split_2026_holdout && cal.time_split_2026_holdout.v4_calibrated) || {};
      els.calibratedEvalCard.appendChild(
        el("div", "", `Model: EB + L2 Logistic + Expectimax MC (${wb.rollouts || 0} rollouts, ${wb.open_slots_remaining || 0} open slots)`)
      );
      els.calibratedEvalCard.appendChild(
        el("div", "", `5-Fold CV (${cal.valid_games || 0}G): Brier ${v4.brier ?? "--"} · AUC ${v4.auc ?? "--"} · Acc ${v4.accuracy ? (v4.accuracy * 100).toFixed(1) + "%" : "--"} · ECE ${v4.ece ?? "--"}`)
      );
      els.calibratedEvalCard.appendChild(
        el("div", "", `2026 Time-Split Holdout: Brier ${ts.brier ?? "--"} · AUC ${ts.auc ?? "--"} · Blue Prior ${cal.blue_side_win_rate_pct ?? 52.68}%`)
      );
    }

    clearNode(els.winProbFactorsList);
    const wb = council.win_probability_breakdown || {};
    (wb.factors || []).forEach((f) => {
      const row = el("div", "factor-row");
      row.appendChild(el("span", "", f.label));
      const d = Number(f.blue_delta_pct || 0);
      const cls = d > 0 ? "blue-text" : d < 0 ? "red-text" : "mono-micro";
      row.appendChild(el("span", `factor-delta ${cls}`, `${d >= 0 ? "+" : ""}${d}% Blue`));
      els.winProbFactorsList.appendChild(row);
    });
  }

  function renderRostersAndVaultTab(session, council) {
    const lockouts = session.fearless_lockouts || [];
    els.lockoutCountBadge.textContent = `${lockouts.length} Locked`;
    els.vaultSummaryMeta.textContent = `${lockouts.length} champions locked across prior games`;

    clearNode(els.fearlessVaultList);
    if (!lockouts.length) {
      els.fearlessVaultList.appendChild(el("span", "muted-note", "Game 1 open — no Fearless lockouts yet."));
    } else {
      lockouts.forEach((r) => {
        els.fearlessVaultList.appendChild(el("span", "vault-chip", `${r.champion} (G${r.origin_game} · ${r.picked_by_team})`));
      });
    }

    const tp = council.ten_player_analysis || {};
    const buildEditor = (container, players, sideKey) => {
      clearNode(container);
      (players || []).forEach((p) => {
        const row = el("div", "roster-row");
        row.dataset.role = p.role;
        row.dataset.side = sideKey;
        row.appendChild(el("span", "roster-role-tag", p.role));

        const nameInp = document.createElement("input");
        nameInp.type = "text";
        nameInp.value = p.player_name || p.role;
        nameInp.setAttribute("aria-label", `${sideKey} ${p.role} player name`);
        nameInp.className = "roster-name-inp";
        row.appendChild(nameInp);

        const poolInp = document.createElement("input");
        poolInp.type = "text";
        poolInp.value = (p.comfort_pool || []).join(", ");
        poolInp.placeholder = "Comfort champs (comma-separated)";
        poolInp.setAttribute("aria-label", `${sideKey} ${p.role} comfort pool`);
        poolInp.className = "roster-pool-inp";
        row.appendChild(poolInp);

        const badge = p.locked_champion ? `${p.locked_champion} (${p.pool_fit})` : `${(p.available_comfort || []).length} open`;
        row.appendChild(el("span", `fit-pill fit-${p.pool_fit}`, badge));
        container.appendChild(row);
      });
    };
    buildEditor(els.blueRosterEditor, tp.blue_players, "BLUE");
    buildEditor(els.redRosterEditor, tp.red_players, "RED");
    renderC9EcosystemSection();
  }

  function renderC9EcosystemSection() {
    if (!state.meta || !els.c9PresetButtons || !els.c9ScoutingPoolGrid) return;
    const eco = state.meta.c9_ecosystem || {};
    if (els.c9ChallengersNote && eco.c9_challengers_status) {
      els.c9ChallengersNote.textContent = `C9 Challengers: ${eco.c9_challengers_status}`;
    }

    clearNode(els.c9PresetButtons);
    (eco.roster_presets || []).forEach((preset) => {
      const btn = el("button", `hex-btn btn-sm ${preset.season === "2027" ? "hex-btn-cyan" : "hex-btn-blue"}`, preset.label);
      btn.type = "button";
      btn.title = `${preset.description || ""} | Staff: ${(preset.coaching_staff || []).join(", ")}`;
      btn.addEventListener("click", () => applyC9Preset(preset));
      els.c9PresetButtons.appendChild(btn);
    });

    const groups = [
      ["ALL", "All"],
      ["C9_2027_SIGNING", "2027 Signings"],
      ["FORMER_C9_SUB", "2026 Subs / Ex-C9"],
      ["FORMER_C9", "Former C9"],
      ["TRANSFER_TARGET", "Transfer Targets"],
    ];
    clearNode(els.scoutGroupFilters);
    groups.forEach(([key, label]) => {
      const btn = el("button", `role-btn ${state.scoutGroupFilter === key ? "active" : ""}`, label);
      btn.type = "button";
      btn.addEventListener("click", () => {
        state.scoutGroupFilter = key;
        renderC9EcosystemSection();
      });
      els.scoutGroupFilters.appendChild(btn);
    });

    clearNode(els.c9ScoutingPoolGrid);
    (eco.scouting_pool || []).forEach((p) => {
      if (state.scoutGroupFilter !== "ALL" && p.group !== state.scoutGroupFilter) return;
      const gCls = p.group === "C9_2027_SIGNING" ? "group-signing" : p.group.startsWith("FORMER") ? "group-former" : "";
      const card = el("div", `scout-card ${gCls}`);
      const head = el("div", "scout-card-head");
      head.appendChild(el("strong", "", `${p.player_name} (${p.role})`));
      head.appendChild(el("span", "fit-pill fit-OPEN", p.badge || p.group));
      card.appendChild(head);

      const recLine = p.games > 0
        ? `${p.wins}W/${p.games}G (${p.win_rate_pct}% · EB ${p.eb_win_rate_pct}%)`
        : "0 Tier-1 GRID games (2027 signing)";
      card.appendChild(el("div", "scout-meta", recLine));
      if (p.note) card.appendChild(el("div", "scout-meta", p.note));
      const poolTxt = (p.top_champions || []).length
        ? p.top_champions.slice(0, 4).map((tc) => `${tc.champion}(${tc.games})`).join(", ")
        : (p.comfort_pool || []).join(", ");
      card.appendChild(el("div", "scout-champs", `Pool: ${poolTxt || "--"}`));

      const swapBtn = el("button", "hex-btn hex-btn-gold btn-sm", `Swap into Blue ${p.role}`);
      swapBtn.type = "button";
      swapBtn.addEventListener("click", () => swapPlayerIntoBlueRoster(p));
      card.appendChild(swapBtn);
      els.c9ScoutingPoolGrid.appendChild(card);
    });
  }

  async function applyC9Preset(preset) {
    if (!state.bundle) return;
    hideError();
    const blueRoster = (preset.players || []).map((p) => ({
      role: p.role,
      player_name: p.player_name,
      comfort_pool: p.comfort_pool || [],
    }));
    const redRows = Array.from(els.redRosterEditor.querySelectorAll(".roster-row")).map((row) => ({
      role: row.dataset.role,
      player_name: row.querySelector(".roster-name-inp").value.trim(),
      comfort_pool: row.querySelector(".roster-pool-inp").value,
    }));
    try {
      const sid = state.bundle.session.session_id;
      const bundle = await apiJson(`/api/sessions/${encodeURIComponent(sid)}/roster`, {
        method: "POST",
        body: JSON.stringify({ blue_roster: blueRoster, red_roster: redRows }),
      });
      renderAll(bundle);
    } catch (err) {
      showError(err.message);
    }
  }

  async function swapPlayerIntoBlueRoster(player) {
    if (!state.bundle) return;
    const targetRow = Array.from(els.blueRosterEditor.querySelectorAll(".roster-row")).find(
      (r) => r.dataset.role === player.role
    );
    if (targetRow) {
      targetRow.querySelector(".roster-name-inp").value = player.player_name;
      targetRow.querySelector(".roster-pool-inp").value = (player.comfort_pool || []).join(", ");
    }
    await saveActiveRosters();
  }

  function renderCompRadarSvg(blueRadar, redRadar) {
    clearNode(els.compRadarContainer);
    const axes = [
      ["engage", "Engage"],
      ["poke", "Poke"],
      ["pick", "Pick"],
      ["protect", "Protect"],
      ["split", "Split"],
      ["scaling", "Scaling"],
    ];
    const cx = 170;
    const cy = 140;
    const maxR = 96;
    const svg = svgEl("svg", { viewBox: "0 0 340 280", role: "img", "aria-label": "6-Axis Team Composition Radar" });

    // Concentric Hextech hexagons
    [0.33, 0.66, 1.0].forEach((lvl) => {
      const pts = axes.map((_, i) => {
        const ang = (Math.PI * 2 * i) / axes.length - Math.PI / 2;
        return `${(cx + Math.cos(ang) * maxR * lvl).toFixed(1)},${(cy + Math.sin(ang) * maxR * lvl).toFixed(1)}`;
      }).join(" ");
      svg.appendChild(svgEl("polygon", { points: pts, fill: "none", stroke: "#2b3a4f", "stroke-width": "1" }));
    });

    axes.forEach(([, label], i) => {
      const ang = (Math.PI * 2 * i) / axes.length - Math.PI / 2;
      const x2 = cx + Math.cos(ang) * maxR;
      const y2 = cy + Math.sin(ang) * maxR;
      svg.appendChild(svgEl("line", { x1: cx, y1: cy, x2: x2.toFixed(1), y2: y2.toFixed(1), stroke: "#2b3a4f", "stroke-width": "1" }));
      const lx = cx + Math.cos(ang) * (maxR + 22);
      const ly = cy + Math.sin(ang) * (maxR + 18) + 4;
      const txt = svgEl("text", { x: lx.toFixed(1), y: ly.toFixed(1), fill: "#c8aa6e", "font-size": "11", "font-family": "Fira Code, monospace", "text-anchor": "middle" });
      txt.textContent = label;
      svg.appendChild(txt);
    });

    const addPoly = (radar, fill, stroke) => {
      const pts = axes.map(([key], i) => {
        const val = Math.max(8, Number((radar || {})[key] || 0)) / 100;
        const ang = (Math.PI * 2 * i) / axes.length - Math.PI / 2;
        return `${(cx + Math.cos(ang) * maxR * val).toFixed(1)},${(cy + Math.sin(ang) * maxR * val).toFixed(1)}`;
      }).join(" ");
      svg.appendChild(svgEl("polygon", { points: pts, fill, stroke, "stroke-width": "2" }));
    };

    addPoly(blueRadar, "rgba(30, 167, 253, 0.25)", "#1ea7fd");
    addPoly(redRadar, "rgba(232, 64, 87, 0.22)", "#e84057");
    els.compRadarContainer.appendChild(svg);
  }

  function renderCompTab(council) {
    const cd = council.comp_diagnostics || {};
    const b = cd.blue || {};
    const r = cd.red || {};
    renderCompRadarSvg(b.radar, r.radar);

    clearNode(els.powerCurveStrip);
    [
      { side: "BLUE", cls: "blue-text", data: b },
      { side: "RED", cls: "red-text", data: r },
    ].forEach(({ side, cls, data }) => {
      const box = el("div", "curve-box");
      box.appendChild(el("strong", cls, `${side}: ${data.team_name || side}`));
      const pc = data.power_curve || { early: 5, mid: 5, late: 5 };
      const ds = data.damage_split || { ad_pct: 0, ap_pct: 0, tank_pct: 0 };
      box.appendChild(el("div", "mono-micro", `Early ${pc.early}/10 · Mid ${pc.mid}/10 · Late ${pc.late}/10`));
      box.appendChild(el("div", "mono-micro", `Damage: AD ${ds.ad_pct}% | AP ${ds.ap_pct}% | Tank ${ds.tank_pct}%`));
      els.powerCurveStrip.appendChild(box);
    });

    clearNode(els.vulnerabilitiesGrid);
    [
      { side: "BLUE", cls: "blue-text", data: b },
      { side: "RED", cls: "red-text", data: r },
    ].forEach(({ side, cls, data }) => {
      const col = el("div", "vuln-col");
      col.appendChild(el("strong", cls, `${side}: ${data.team_name || side}`));
      (data.vulnerabilities || []).forEach((v) => {
        col.appendChild(el("div", "vuln-item", `[FLAW · ${v.severity}] ${v.label} -> ${v.exploit}`));
      });
      (data.strengths || []).forEach((s) => {
        col.appendChild(el("div", "strength-item", `[STRENGTH] ${s}`));
      });
      if (!(data.vulnerabilities || []).length && !(data.strengths || []).length) {
        col.appendChild(el("p", "muted-note", "Lock picks to activate live comp vulnerability scanner."));
      }
      els.vulnerabilitiesGrid.appendChild(col);
    });

    clearNode(els.jungleBlueprintBox);
    [
      { cls: "blue-text", data: b },
      { cls: "red-text", data: r },
    ].forEach(({ cls, data }) => {
      const jb = data.jungle_blueprint || {};
      const box = el("div", "curve-box");
      box.appendChild(el("strong", cls, data.team_name || ""));
      box.appendChild(el("p", "rec-note", `Pathing: ${jb.pathing_call || "--"}`));
      box.appendChild(el("p", "rec-note", `Objective: ${jb.objective_priority || "--"}`));
      box.appendChild(el("p", "rec-note", `Win Condition: ${jb.win_condition || "--"}`));
      els.jungleBlueprintBox.appendChild(box);
    });

    clearNode(els.fearlessShiftBox);
    const fs = council.fearless_shift_insights || {};
    [
      { label: "BLUE", cls: "blue-text", item: fs.blue },
      { label: "RED", cls: "red-text", item: fs.red },
    ].forEach(({ label, cls, item }) => {
      if (!item) return;
      const box = el("div", "curve-box");
      box.appendChild(
        el(
          "strong",
          cls,
          `${label}: ${item.team_name} (G1–2: ${item.early_win_rate_pct}% [n=${item.early_games_count}] -> G3–5: ${item.late_win_rate_pct}% [n=${item.late_games_count}])`
        )
      );
      box.appendChild(el("p", "rec-note", item.how_to_win || ""));
      els.fearlessShiftBox.appendChild(box);
    });
  }

  function renderWhatIfAndMacroTab(council) {
    const eq = council.remaining_draft_equity || {};
    const adv = council.side_selection_advice || {};
    els.equityBadge.textContent = `Edge: ${eq.advantage || "EVEN"}`;
    clearNode(els.equitySummaryBox);
    els.equitySummaryBox.appendChild(
      el("div", "", `Remaining Verified Pool Equity: Blue ${eq.blue ? eq.blue.equity_score : 0} vs Red ${eq.red ? eq.red.equity_score : 0}`)
    );
    els.equitySummaryBox.appendChild(
      el("div", "", `Next-Game Side Advisor: Recommend ${adv.recommended_side_next_game || "BLUE"} — ${adv.rationale || ""}`)
    );

    clearNode(els.macroComparison);
    const mm = council.macro_matchup || {};
    [
      { label: "BLUE", cls: "blue-text", m: mm.blue || {} },
      { label: "RED", cls: "red-text", m: mm.red || {} },
    ].forEach(({ label, cls, m }) => {
      const card = el("div", "macro-card");
      card.appendChild(el("strong", cls, `${label}: ${m.team_name || ""}`));
      const metrics = [
        ["Verified Record", `${m.wins || 0}W/${m.games_played || 0}G (${m.win_rate_pct || 0}%)`],
        ["Wilson Lower Bound", `${m.wilson_lower_pct || 0}%`],
        ["2026 Feats of Strength", `${m.feats_of_strength_rate_pct || 0}%`],
        ["Avg GD@15", `${Number(m.avg_gold_diff_15 || 0) >= 0 ? "+" : ""}${m.avg_gold_diff_15 || 0}`],
        ["Avg Voidgrubs / Dragons", `${m.avg_voidgrubs || 0} / ${m.avg_dragons || 0}`],
        ["Blue / Red Win Rate", `${m.blue_win_rate_pct || 0}% / ${m.red_win_rate_pct || 0}%`],
      ];
      metrics.forEach(([k, v]) => {
        const row = el("div", "macro-row");
        row.appendChild(el("span", "muted-note", k));
        row.appendChild(el("strong", "mono-micro", v));
        card.appendChild(row);
      });
      els.macroComparison.appendChild(card);
    });
  }

  function renderAll(bundle) {
    state.bundle = bundle;
    const { session, council, audit_chain } = bundle;
    els.auditChainBadge.textContent = `SHA-256: ${audit_chain.valid ? "OK" : "TAMPER"} (${audit_chain.entries})`;
    els.auditChainBadge.className = `hex-badge ${audit_chain.valid ? "badge-success" : "badge-danger"}`;

    renderStageAndBoard(session, council);
    renderPruningAndQuickRecs(council);
    renderChampionGrid();
    renderCouncilTab(council);
    renderRostersAndVaultTab(session, council);
    renderCompTab(council);
    renderWhatIfAndMacroTab(council);
  }

  async function createSession(opts) {
    hideError();
    try {
      const bundle = await apiJson("/api/sessions", {
        method: "POST",
        body: JSON.stringify({
          blue_team: els.blueTeamSelect.value || "Cloud9 Kia",
          red_team: els.redTeamSelect.value || "Team Liquid",
          format_bo: Number(els.formatSelect.value || 5),
          mode: els.modeSelect.value || "HARD_FEARLESS",
          preset_game2_demo: Boolean(opts && opts.presetGame2),
          preset_mid_draft_7picks: Boolean(opts && opts.presetMidDraft),
        }),
      });
      els.provenanceCard.classList.add("hidden");
      clearNode(els.whatIfOutput);
      els.whatIfOutput.textContent = "Click 'Simulate Top 2' to project role-pool depletion across upcoming turns.";
      resetTimer();
      renderAll(bundle);
    } catch (err) {
      showError(err.message);
    }
  }

  async function submitAction(champion, roleHint) {
    if (!state.bundle) return;
    hideError();
    try {
      const sid = state.bundle.session.session_id;
      const bundle = await apiJson(`/api/sessions/${encodeURIComponent(sid)}/action`, {
        method: "POST",
        body: JSON.stringify({ champion, role_hint: roleHint || null }),
      });
      resetTimer();
      renderAll(bundle);
      maybeAutoEnemyStep(bundle);
    } catch (err) {
      showError(err.message);
    }
  }

  async function maybeAutoEnemyStep(bundle) {
    if (!els.autoEnemyToggle.checked || state.autoEnemyBusy) return;
    const ns = bundle.session.next_slot;
    if (!ns || bundle.session.is_series_over || ns.side !== "RED") return;
    state.autoEnemyBusy = true;
    try {
      await new Promise((r) => setTimeout(r, 320));
      const nextBundle = await apiJson(`/api/sessions/${encodeURIComponent(bundle.session.session_id)}/auto-step`, {
        method: "POST",
        body: "{}",
      });
      resetTimer();
      renderAll(nextBundle);
      state.autoEnemyBusy = false;
      maybeAutoEnemyStep(nextBundle);
    } catch (err) {
      state.autoEnemyBusy = false;
      showError(err.message);
    }
  }

  async function runAutoStep() {
    if (!state.bundle) return;
    hideError();
    try {
      const sid = state.bundle.session.session_id;
      const bundle = await apiJson(`/api/sessions/${encodeURIComponent(sid)}/auto-step`, {
        method: "POST",
        body: "{}",
      });
      resetTimer();
      renderAll(bundle);
    } catch (err) {
      showError(err.message);
    }
  }

  async function undoAction() {
    if (!state.bundle) return;
    hideError();
    try {
      const sid = state.bundle.session.session_id;
      const bundle = await apiJson(`/api/sessions/${encodeURIComponent(sid)}/undo`, { method: "POST", body: "{}" });
      resetTimer();
      renderAll(bundle);
    } catch (err) {
      showError(err.message);
    }
  }

  async function completeGame(winnerSide) {
    if (!state.bundle) return;
    hideError();
    try {
      const sid = state.bundle.session.session_id;
      const bundle = await apiJson(`/api/sessions/${encodeURIComponent(sid)}/complete-game`, {
        method: "POST",
        body: JSON.stringify({ winner_side: winnerSide, swap_sides: els.swapSidesCheckbox.checked }),
      });
      resetTimer();
      renderAll(bundle);
    } catch (err) {
      showError(err.message);
    }
  }

  async function saveActiveRosters() {
    if (!state.bundle) return;
    hideError();
    const collect = (container) =>
      Array.from(container.querySelectorAll(".roster-row")).map((row) => ({
        role: row.dataset.role,
        player_name: row.querySelector(".roster-name-inp").value.trim(),
        comfort_pool: row.querySelector(".roster-pool-inp").value,
      }));
    try {
      const sid = state.bundle.session.session_id;
      const bundle = await apiJson(`/api/sessions/${encodeURIComponent(sid)}/roster`, {
        method: "POST",
        body: JSON.stringify({
          blue_roster: collect(els.blueRosterEditor),
          red_roster: collect(els.redRosterEditor),
        }),
      });
      renderAll(bundle);
    } catch (err) {
      showError(err.message);
    }
  }

  async function inspectGridGame(seriesId, gameNum) {
    hideError();
    try {
      const data = await apiJson(`/api/series/${encodeURIComponent(seriesId)}/games/${gameNum}`);
      const g = data.game;
      clearNode(els.provenanceBody);
      els.provenanceBody.appendChild(el("div", "mono-gold", `${data.series_id} · Game ${g.game_number} · ${data.tournament_name} (Patch ${g.patch} · ${g.duration_min > 0 ? g.duration_min + "m" : "duration N/A"})`));
      [
        { label: "BLUE", cls: "blue-text", t: g.blue },
        { label: "RED", cls: "red-text", t: g.red },
      ].forEach(({ label, cls, t }) => {
        const box = el("div", "curve-box");
        box.appendChild(el("strong", cls, `${label}: ${t.team_name} (${t.won ? "WIN" : "LOSS"}) · K/D ${t.kills}/${t.deaths}`));
        const gdStr = t.gold_diff_15 !== null && t.gold_diff_15 !== undefined ? `${t.gold_diff_15 >= 0 ? "+" : ""}${t.gold_diff_15}` : "N/A";
        const grStr = t.voidgrubs !== null && t.voidgrubs !== undefined ? String(t.voidgrubs) : "N/A";
        const drStr = t.dragons !== null && t.dragons !== undefined ? String(t.dragons) : "N/A";
        const ftStr = t.secured_feats_of_strength === null || t.secured_feats_of_strength === undefined ? "N/A" : (t.secured_feats_of_strength ? "YES" : "NO");
        box.appendChild(el("div", "mono-micro", `GD@15: ${gdStr} · Grubs: ${grStr} · Drakes: ${drStr} · Feats: ${ftStr}`));
        box.appendChild(el("div", "", `Picks: ${(t.picks || []).join(", ")}`));
        box.appendChild(el("div", "mono-micro", `Bans: ${(t.bans && t.bans.length) ? t.bans.join(", ") : "N/A (no .zst stream)"}`));
        els.provenanceBody.appendChild(box);
      });
      if (data.early_jungle_path && data.early_jungle_path.length) {
        const jp = el("div", "jungle-path-box");
        const pts = data.early_jungle_path.slice(0, 6).map((pt) => `${Math.round(pt.t_sec / 60)}m:${pt.player}(${pt.x},${pt.y})`).join(" | ");
        jp.textContent = `Early Pathing Samples (.zst): ${pts}`;
        els.provenanceBody.appendChild(jp);
      }
      switchTab("council");
      els.provenanceCard.classList.remove("hidden");
    } catch (err) {
      showError(err.message);
    }
  }

  async function runWhatIfTop2() {
    if (!state.bundle) return;
    const recs = (state.bundle.council.recommendations || []).slice(0, 2).map((r) => r.champion);
    if (!recs.length) return;
    hideError();
    try {
      const sid = state.bundle.session.session_id;
      const data = await apiJson(`/api/sessions/${encodeURIComponent(sid)}/what-if`, {
        method: "POST",
        body: JSON.stringify({ champions: recs }),
      });
      const sim = data.simulation;
      const steps = sim.applied_steps.map((s) => `#${s.order} ${s.side} ${s.action_type}: ${s.champion}`).join(" -> ");
      const bFmt = ROLES.map((r) => `${r}:${sim.remaining_blue_by_role[r]} (${sim.blue_pool_delta[r]})`).join(" | ");
      const rFmt = ROLES.map((r) => `${r}:${sim.remaining_red_by_role[r]} (${sim.red_pool_delta[r]})`).join(" | ");
      clearNode(els.whatIfOutput);
      els.whatIfOutput.appendChild(el("div", "mono-gold", `Simulated: ${steps}`));
      els.whatIfOutput.appendChild(el("div", "mono-micro", `Blue Legal Pool: ${bFmt}`));
      els.whatIfOutput.appendChild(el("div", "mono-micro", `Red Legal Pool: ${rFmt}`));
    } catch (err) {
      showError(err.message);
    }
  }

  function exportBriefing() {
    if (!state.bundle) return;
    const sid = state.bundle.session.session_id;
    window.location.href = `/api/sessions/${encodeURIComponent(sid)}/briefing.md`;
  }

  function exportJsonSnapshot() {
    if (!state.bundle) return;
    const raw = JSON.stringify(state.bundle.session, null, 2);
    const blob = new Blob([raw], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `skydraft_${state.bundle.session.session_id}.json`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  async function refreshGrid() {
    hideError();
    try {
      const res = await apiJson("/api/grid/refresh", { method: "POST", body: JSON.stringify({ prefer_live: true }) });
      state.meta.data_source = res.data_source;
      state.meta.dataset_window = res.dataset_window;
      state.meta.series_count = res.series_count;
      renderTelemetryMeta(state.meta);
      if (state.bundle) {
        const refreshed = await apiJson(`/api/sessions/${encodeURIComponent(state.bundle.session.session_id)}`);
        renderAll(refreshed);
      }
    } catch (err) {
      showError(err.message);
    }
  }

  function bindEvents() {
    els.dismissErrorBtn.addEventListener("click", hideError);
    els.newSeriesBtn.addEventListener("click", () => createSession({}));
    els.demoGame2Btn.addEventListener("click", () => createSession({ presetGame2: true }));
    els.demoMidDraftBtn.addEventListener("click", () => createSession({ presetMidDraft: true }));
    els.applyTopRecBtn.addEventListener("click", () => {
      const top = state.bundle && state.bundle.council.recommendations && state.bundle.council.recommendations[0];
      if (top) submitAction(top.champion, top.target_role);
    });
    els.autoStepBtn.addEventListener("click", runAutoStep);
    els.undoBtn.addEventListener("click", undoAction);
    els.blueWinBtn.addEventListener("click", () => completeGame("BLUE"));
    els.redWinBtn.addEventListener("click", () => completeGame("RED"));
    els.saveRostersBtn.addEventListener("click", saveActiveRosters);
    els.closeProvenanceBtn.addEventListener("click", () => els.provenanceCard.classList.add("hidden"));
    els.runWhatIfBtn.addEventListener("click", runWhatIfTop2);
    els.exportBriefingBtn.addEventListener("click", exportBriefing);
    els.exportJsonBtn.addEventListener("click", exportJsonSnapshot);
    els.refreshGridBtn.addEventListener("click", refreshGrid);
    els.timerToggleBtn.addEventListener("click", toggleTimer);
    els.timerResetBtn.addEventListener("click", resetTimer);

    els.champSearchInput.addEventListener("input", (e) => {
      state.searchQuery = e.target.value;
      renderChampionGrid();
    });

    document.querySelectorAll(".deck-tab").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });

    document.addEventListener("keydown", (e) => {
      const tag = document.activeElement ? document.activeElement.tagName : "";
      const typing = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";
      if (e.key === "/" && !typing) {
        e.preventDefault();
        els.champSearchInput.focus();
      } else if (e.key === "Enter" && !typing) {
        if (!els.applyTopRecBtn.disabled) els.applyTopRecBtn.click();
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z" && !typing) {
        e.preventDefault();
        if (!els.undoBtn.disabled) undoAction();
      }
    });
  }

  async function boot() {
    bindEvents();
    renderTimer();
    try {
      const meta = await apiJson("/api/meta");
      state.meta = meta;
      meta.champions.forEach((c) => state.champMap.set(c.name, c));
      renderTelemetryMeta(meta);
      populateTeamSelectors(meta.teams);
      renderRoleFilters();
      // Start with Game 2 Fearless Demo loaded (10 champions locked in Vault)
      await createSession({ presetGame2: true });
    } catch (err) {
      showError(`Failed to boot War Room: ${err.message}`);
    }
  }

  boot();
})();
