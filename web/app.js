/* SkyDraft AI v6.0 — LCK 2026 Broadcast Coach Stage Client (Zero XSS Sinks, Dual Theme) */

(() => {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const ROLES = ["TOP", "JUNGLE", "MID", "BOT", "SUPPORT"];

  // Pro esports nickname shortcuts for instant search under 30-second draft clock
  const CHAMP_ALIASES = {
    j4: "jarvan iv",
    tf: "twisted fate",
    mf: "miss fortune",
    lb: "leblanc",
    gp: "gangplank",
    ks: "k'sante",
    ksante: "k'sante",
    ez: "ezreal",
    kaisa: "kai'sa",
    xin: "xin zhao",
    ren: "renekton",
    ali: "alistar",
    naut: "nautilus",
    ori: "orianna",
    cait: "caitlyn",
    sej: "sejuani",
    morde: "mordekaiser",
    cam: "camille",
    wu: "wukong",
    panth: "pantheon",
    noc: "nocturne",
    tk: "tahm kench",
    sol: "aurelion sol",
    asol: "aurelion sol",
  };

  const state = {
    meta: null,
    bundle: null,
    roleFilter: "ALL",
    traitFilter: "ALL",
    searchQuery: "",
    activeTab: "council",
    lightTheme: false,
    timerSec: 30,
    timerHandle: null,
    autoEnemyBusy: false,
    scoutGroupFilter: "ALL",
    champMap: new Map(),
  };

  const els = {
    seriesGamePills: document.getElementById("seriesGamePills"),
    vaultQuickJumpBtn: document.getElementById("vaultQuickJumpBtn"),
    headerLockoutText: document.getElementById("headerLockoutText"),
    themeToggleBtn: document.getElementById("themeToggleBtn"),
    themeToggleLabel: document.getElementById("themeToggleLabel"),
    dataToolsBtn: document.getElementById("dataToolsBtn"),
    dataToolsPopover: document.getElementById("dataToolsPopover"),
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
    timerProgressBar: document.getElementById("timerProgressBar"),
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
    traitFilters: document.getElementById("traitFilters"),
    championGrid: document.getElementById("championGrid"),
    lockoutCountBadge: document.getElementById("lockoutCountBadge"),
    verifierBadge: document.getElementById("verifierBadge"),
    depletionAlerts: document.getElementById("depletionAlerts"),
    recommendationsList: document.getElementById("recommendationsList"),
    latencyBadge: document.getElementById("latencyBadge"),
    calibratedEvalCard: document.getElementById("calibratedEvalCard"),
    reliabilityChartWrap: document.getElementById("reliabilityChartWrap"),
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
    spatialHeatmapRow: document.getElementById("spatialHeatmapRow"),
    jungleBlueprintBox: document.getElementById("jungleBlueprintBox"),
    pinchMeterBox: document.getElementById("pinchMeterBox"),
    fearlessShiftBox: document.getElementById("fearlessShiftBox"),
    runWhatIfBtn: document.getElementById("runWhatIfBtn"),
    whatIfOutput: document.getElementById("whatIfOutput"),
    equityBadge: document.getElementById("equityBadge"),
    equitySummaryBox: document.getElementById("equitySummaryBox"),
    macroComparison: document.getElementById("macroComparison"),
  };

  function chartPalette() {
    return state.lightTheme
      ? {
          bg: "#F8FAFC",
          panel: "#EEF2F7",
          grid: "#CBD5E1",
          axis: "#475569",
          label: "#334155",
          blue: "#0284C7",
          blueFill: "rgba(2, 132, 199, 0.22)",
          red: "#E11D48",
          redFill: "rgba(225, 29, 72, 0.18)",
          cyan: "#0D9488",
          gold: "#B45309",
          lane: "#CBD5E1",
          jungle: "#E2E8F0",
          river: "#BAE6FD",
          grubs: "#7C3AED",
          drake: "#D97706",
        }
      : {
          bg: "#0B1220",
          panel: "#111A2B",
          grid: "#233046",
          axis: "#64748B",
          label: "#94A3B8",
          blue: "#38BDF8",
          blueFill: "rgba(56, 189, 248, 0.25)",
          red: "#F43F5E",
          redFill: "rgba(244, 63, 94, 0.22)",
          cyan: "#10B981",
          gold: "#F59E0B",
          lane: "#1E2B42",
          jungle: "#121C2D",
          river: "#163A59",
          grubs: "#C084FC",
          drake: "#FBBF24",
        };
  }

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
      img.addEventListener("error", () => img.remove());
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

  /* Calm Ambient 30-Second Stage Timer */
  function renderTimer() {
    els.stageTimerValue.textContent = `${state.timerSec}s`;
    els.stageTimerValue.classList.toggle("urgent", state.timerSec <= 8);
    els.timerToggleBtn.textContent = state.timerHandle ? "Pause" : "Start";
    if (els.timerProgressBar) {
      const pct = Math.max(0, Math.min(100, (state.timerSec / 30) * 100));
      els.timerProgressBar.style.width = `${pct}%`;
      els.timerProgressBar.classList.toggle("mid", state.timerSec <= 15 && state.timerSec > 8);
      els.timerProgressBar.classList.toggle("low", state.timerSec <= 8);
    }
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
      els.dataSourceBadge.className = "sd-chip chip-ok";
    } else if (meta.data_source === "GRID_OFFICIAL_STARTER") {
      els.dataSourceBadge.textContent = `Cloud9 x GRID (${meta.series_count} series)`;
      els.dataSourceBadge.className = "sd-chip chip-ok";
    } else {
      const calN = (meta.calibrated_model_summary && meta.calibrated_model_summary.dataset_summary && meta.calibrated_model_summary.dataset_summary.valid_games) || 0;
      els.dataSourceBadge.textContent = calN > 0
        ? `Calibrated ${calN}G (${meta.series_count} series)`
        : `GRID Schema (${meta.series_count} series)`;
      els.dataSourceBadge.className = "sd-chip chip-ok";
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
      const lbl = role === "ALL" ? "All" : role === "JUNGLE" ? "Jgl" : role === "SUPPORT" ? "Sup" : role[0] + role.slice(1).toLowerCase();
      const btn = el("button", `role-btn ${state.roleFilter === role ? "active" : ""}`, lbl);
      btn.type = "button";
      btn.addEventListener("click", () => {
        state.roleFilter = role;
        renderRoleFilters();
        renderChampionGrid();
      });
      els.roleFilters.appendChild(btn);
    });
  }

  function renderSeriesTimeline(session) {
    if (!els.seriesGamePills) return;
    clearNode(els.seriesGamePills);
    const total = Number(session.format_bo || 5);
    const cur = Number(session.current_game_number || 1);
    const history = session.completed_games || [];
    for (let g = 1; g <= total; g += 1) {
      const done = history.find((item) => item.game_number === g);
      let cls = "game-pill";
      let txt = `G${g}`;
      if (done) {
        const blueWon = done.winner_side === "BLUE" || done.winner_team === session.blue_team;
        cls += blueWon ? " done-blue" : " done-red";
        txt = `G${g} ${blueWon ? "B" : "R"}`;
      } else if (g === cur && !session.is_series_over) {
        cls += " is-live";
        txt = `G${g} Live`;
      }
      els.seriesGamePills.appendChild(el("span", cls, txt));
    }
    const lockCount = (session.fearless_lockouts || []).length;
    if (els.headerLockoutText) {
      els.headerLockoutText.textContent = `${lockCount} Locked`;
    }
  }

  function renderCompHealthPills(container, comp) {
    clearNode(container);
    if (!comp || !comp.damage_split) return;
    const d = comp.damage_split;
    const adWarn = d.ad_pct >= 80 && d.ap_pct === 0;
    const apWarn = d.ap_pct >= 80 && d.ad_pct === 0;
    const tankWarn = d.tank_pct === 0 && (d.ad_pct + d.ap_pct) > 0;
    container.appendChild(el("span", `health-chip ${adWarn ? "warn" : ""}`, `AD ${d.ad_pct}%`));
    container.appendChild(el("span", `health-chip ${apWarn ? "warn" : ""}`, `AP ${d.ap_pct}%`));
    container.appendChild(el("span", `health-chip ${tankWarn ? "warn" : d.tank_pct >= 20 ? "good" : ""}`, tankWarn ? "No Tank" : `Tank ${d.tank_pct}%`));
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
      top.appendChild(el("span", "pick-champ-name", champ || (isNext ? "Locking Now..." : `Open ${side[0]}${i + 1}`)));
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
    renderSeriesTimeline(session);
    els.blueTeamLabel.textContent = session.blue_team;
    els.redTeamLabel.textContent = session.red_team;
    els.blueScoreLabel.textContent = String(session.blue_series_wins);
    els.redScoreLabel.textContent = String(session.red_series_wins);
    els.gamePhaseLabel.textContent = `GAME ${session.current_game_number} · BO${session.format_bo} · ${session.mode.replace("_", " ")}`;

    const bComp = council.comp_diagnostics && council.comp_diagnostics.blue;
    const rComp = council.comp_diagnostics && council.comp_diagnostics.red;
    renderCompHealthPills(els.blueCompMini, bComp);
    renderCompHealthPills(els.redCompMini, rComp);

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

    // Plain-English Coach Verdict (Math proof cleanly homed in Tab 1 Model Calibration Proof!)
    if (els.winProbMetaLine) {
      const diff = Number(bPct) - 50;
      let edgeTxt = "Even Draft Matchup";
      if (diff >= 12) edgeTxt = `Strong ${session.blue_team} Edge`;
      else if (diff >= 4) edgeTxt = `Slight ${session.blue_team} Edge`;
      else if (diff <= -12) edgeTxt = `Strong ${session.red_team} Edge`;
      else if (diff <= -4) edgeTxt = `Slight ${session.red_team} Edge`;
      const r5Risk = wb.r5_counter_risk_pct !== undefined ? Number(wb.r5_counter_risk_pct).toFixed(1) : "0.0";
      const calGames = (council.calibrated_eval && council.calibrated_eval.valid_games) || 1697;
      els.winProbMetaLine.textContent = `${edgeTxt} (±${sigma}% uncertainty · R5 counter risk -${r5Risk}%) · Calibrated on ${calGames.toLocaleString("en-US")} pro games`;
    }

    const nextSlot = session.next_slot;
    if (session.is_series_over) {
      const winner = session.blue_series_wins > session.red_series_wins ? session.blue_team : session.red_team;
      els.activeTurnLabel.textContent = `SERIES COMPLETE — WINNER: ${winner}`;
    } else if (nextSlot) {
      const lockedTotal = (session.blue_picks || []).length + (session.red_picks || []).length;
      els.activeTurnLabel.textContent = `Step ${nextSlot.order}/20 · ${nextSlot.team} (${nextSlot.side}) ${nextSlot.action_type} · ${lockedTotal}/10 LOCKED`;
    } else {
      els.activeTurnLabel.textContent = `Game ${session.current_game_number} Draft Complete (20/20)`;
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

  function shortCoachRationale(rec) {
    const raw = `${rec.macro_tempo_note || ""} ${rec.pool_scout_note || ""}`;
    if (/armor frontline|heavy-ad/i.test(raw)) return "Punishes enemy Heavy-AD comp";
    if (/lack of frontline|zero enemy frontline/i.test(raw)) return "Punishes enemy with no frontline";
    if (/verified comfort pool/i.test(raw)) return "Verified player comfort pick";
    if (/tempo|feats of strength/i.test(raw)) return "Strong early tempo & objectives";
    return `Wilson floor ${rec.wilson_lower_pct}% (n=${rec.sample_size})`;
  }

  function formatCoachCallout(raw) {
    const text = String(raw || "").replace(/^Exploit\s+/i, "").replace(/\s*->\s*/g, " → ");
    if (/heavy ad/i.test(text)) return "Heavy AD → Armor Tank";
    if (/heavy ap/i.test(text)) return "Heavy AP → MR / Frontline";
    if (/immobile carry/i.test(text)) return "Immobile Carry → Dive / Pick";
    if (/zero enemy frontline|no frontline/i.test(text)) return "No Frontline → Hard Engage";
    if (/low engage/i.test(text)) return "Low Engage → Poke / Disengage";
    return text.length > 34 ? `${text.slice(0, 32)}…` : text;
  }

  function renderPruningAndQuickRecs(council) {
    const funnel = council.search_space_funnel || {};
    const openRoles = (funnel.open_roles_target || []).join("/") || "DONE";
    els.pruningStepsBadge.textContent = `${funnel.weakness_targeted_candidates || funnel.role_legal_candidates || 0} priority (${openRoles})`;

    clearNode(els.exploitPills);
    const exploits = funnel.active_exploits || [];
    if (!exploits.length) {
      els.exploitPills.appendChild(el("span", "muted-note", "Lock picks to detect opponent damage skew & frontline gaps."));
    } else {
      exploits.forEach((ex) => {
        const pill = el("span", "exploit-pill", formatCoachCallout(ex));
        pill.title = String(ex).replace(/\s*->\s*/g, " → ");
        els.exploitPills.appendChild(pill);
      });
    }

    clearNode(els.quickRecStrip);
    const recs = (council.recommendations || []).slice(0, 3);
    if (!recs.length) {
      els.quickRecStrip.appendChild(el("span", "muted-note", "Draft complete — commit game winner to advance Fearless series."));
      return;
    }
    recs.forEach((rec, idx) => {
      const btn = el("button", "quick-rec-card");
      btn.type = "button";
      btn.appendChild(makePortraitBox(rec.champion));
      const body = el("div", "quick-rec-body");
      body.appendChild(el("div", "quick-rec-title", `#${idx + 1} ${rec.action_type} ${rec.champion}`));
      body.appendChild(el("div", "quick-rec-meta", `${rec.target_role || "FLEX"} · +${rec.winrate_delta_pct}% Win · ${rec.score}/100`));
      body.appendChild(el("div", "quick-rec-why", shortCoachRationale(rec)));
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
    const rawQ = state.searchQuery.trim().toLowerCase();
    const mappedQ = CHAMP_ALIASES[rawQ] || rawQ;

    clearNode(els.championGrid);
    state.meta.champions.forEach((c) => {
      if (state.roleFilter !== "ALL" && !c.roles.includes(state.roleFilter)) return;
      const hay = `${c.name} ${c.roles.join(" ")} ${c.archetype} ${c.damage_profile}`.toLowerCase();
      if (state.traitFilter !== "ALL") {
        if (state.traitFilter === "TANK" && !hay.includes("tank")) return;
        if (state.traitFilter === "AP" && !hay.includes("ap")) return;
        if (state.traitFilter === "ENGAGE" && !hay.includes("engage") && !hay.includes("dive")) return;
      }
      if (mappedQ && !hay.includes(mappedQ)) return;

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
      ? `Rules Verified (0 illegal · ${council.rejected_hallucinations} filtered)`
      : `Verifier Alert (${council.rejected_hallucinations} filtered)`;
    els.verifierBadge.className = `sd-chip ${council.verifier_passed ? "chip-ok" : "chip-danger"}`;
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
        tg.appendChild(el("span", `side-pill ${rec.action_type === "BAN" ? "red" : "blue"}`, rec.action_type));
        tg.appendChild(el("strong", "rec-champ", rec.champion));
        tg.appendChild(el("span", "sd-chip", rec.target_role || "FLEX"));
        tg.appendChild(el("span", "rec-score", `+${rec.winrate_delta_pct}% Win · ${rec.score}/100 · Floor ${rec.wilson_lower_pct}% (n=${rec.sample_size})`));
        head.appendChild(tg);

        const applyBtn = el("button", "sd-btn-accent sm", `Apply ${rec.action_type}`);
        applyBtn.type = "button";
        applyBtn.addEventListener("click", () => submitAction(rec.champion, rec.target_role));
        head.appendChild(applyBtn);
        card.appendChild(head);

        const reasons = el("div", "rec-reasons");
        const addReason = (cls, lbl, txt) => {
          const r = el("div", "rec-reason-row");
          r.appendChild(el("span", `reason-tag ${cls}`, lbl));
          r.appendChild(el("span", "", txt));
          reasons.appendChild(r);
        };
        addReason("pool", "Player Pool", rec.pool_scout_note);
        addReason("macro", "Comp & Fit", String(rec.macro_tempo_note || "").replace(/^\[EXPLOIT \+\d+\]\s*/i, ""));
        addReason("rule", "Rule Check", rec.skeptic_note);
        card.appendChild(reasons);

        if (rec.verified_citations && rec.verified_citations.length) {
          const cRow = el("div", "rec-citations");
          rec.verified_citations.forEach((cit) => {
            const cBtn = el("button", "citation-btn", `${cit.series_id} · G${cit.game_number}: ${cit.detail}`);
            cBtn.type = "button";
            cBtn.addEventListener("click", () => inspectGridGame(cit.series_id, cit.game_number));
            cRow.appendChild(cBtn);
          });
          card.appendChild(cRow);
        }
        els.recommendationsList.appendChild(card);
      });
    }

    // Visual Green/Red Driver Bars ("What's Driving the Edge")
    clearNode(els.winProbFactorsList);
    const wb = council.win_probability_breakdown || {};
    (wb.factors || []).forEach((f) => {
      const row = el("div", "factor-row");
      const top = el("div", "factor-top");
      top.appendChild(el("span", "", f.label));
      const d = Number(f.blue_delta_pct || 0);
      const cls = d > 0 ? "blue-text" : d < 0 ? "red-text" : "mono-micro";
      top.appendChild(el("span", `factor-delta ${cls}`, `${d >= 0 ? "+" : ""}${d}% Blue`));
      row.appendChild(top);

      const tr = el("div", "factor-bar-track");
      const bar = el("div", `factor-bar-fill ${d >= 0 ? "pos" : "neg"}`);
      bar.style.width = `${Math.min(100, Math.max(4, Math.abs(d) * 5))}%`;
      tr.appendChild(bar);
      row.appendChild(tr);
      els.winProbFactorsList.appendChild(row);
    });

    if (els.calibratedEvalCard) {
      clearNode(els.calibratedEvalCard);
      const cal = council.calibrated_eval || {};
      const cv = cal.cv_5fold || {};
      const v5 = cv.v5_calibrated_decay || cv.v4_calibrated || {};
      const ts = (cal.time_split_2026_holdout && (cal.time_split_2026_holdout.v5_calibrated_decay || cal.time_split_2026_holdout.v4_calibrated)) || {};
      const hlTxt = cal.temporal_half_life_days ? ` · Patch Decay t1/2=${cal.temporal_half_life_days}d` : "";
      els.calibratedEvalCard.appendChild(
        el("div", "", `Model v5.0: EB + L2 Logistic${hlTxt} + Expectimax MC (${wb.rollouts || 0} rollouts)`)
      );
      els.calibratedEvalCard.appendChild(
        el("div", "", `5-Fold CV (${cal.valid_games || 0}G): Brier ${v5.brier ?? "--"} · AUC ${v5.auc ?? "--"} · Acc ${v5.accuracy ? (v5.accuracy * 100).toFixed(1) + "%" : "--"} · ECE ${v5.ece ?? "--"}`)
      );
      els.calibratedEvalCard.appendChild(
        el("div", "", `2026 Holdout: Brier ${ts.brier ?? "--"} · AUC ${ts.auc ?? "--"} · Blue Prior ${cal.blue_side_win_rate_pct ?? 52.68}%`)
      );
      renderReliabilityChartSvg(cal);
    }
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
      const btn = el("button", `sd-pill-btn sm ${preset.season === "2027" ? "accent-blue" : "accent-gold"}`, preset.label);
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

      const swapBtn = el("button", "sd-pill-btn sm accent-blue", `Swap into Blue ${p.role}`);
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
    const pal = chartPalette();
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

    [0.33, 0.66, 1.0].forEach((lvl) => {
      const pts = axes.map((_, i) => {
        const ang = (Math.PI * 2 * i) / axes.length - Math.PI / 2;
        return `${(cx + Math.cos(ang) * maxR * lvl).toFixed(1)},${(cy + Math.sin(ang) * maxR * lvl).toFixed(1)}`;
      }).join(" ");
      svg.appendChild(svgEl("polygon", { points: pts, fill: "none", stroke: pal.grid, "stroke-width": "1.2" }));
    });

    axes.forEach(([, label], i) => {
      const ang = (Math.PI * 2 * i) / axes.length - Math.PI / 2;
      const x2 = cx + Math.cos(ang) * maxR;
      const y2 = cy + Math.sin(ang) * maxR;
      svg.appendChild(svgEl("line", { x1: cx, y1: cy, x2: x2.toFixed(1), y2: y2.toFixed(1), stroke: pal.grid, "stroke-width": "1" }));
      const lx = cx + Math.cos(ang) * (maxR + 22);
      const ly = cy + Math.sin(ang) * (maxR + 18) + 4;
      const txt = svgEl("text", { x: lx.toFixed(1), y: ly.toFixed(1), fill: pal.label, "font-size": "11", "font-weight": "700", "font-family": "Plus Jakarta Sans, sans-serif", "text-anchor": "middle" });
      txt.textContent = label;
      svg.appendChild(txt);
    });

    const addPoly = (radar, fill, stroke) => {
      const pts = axes.map(([key], i) => {
        const val = Math.max(8, Number((radar || {})[key] || 0)) / 100;
        const ang = (Math.PI * 2 * i) / axes.length - Math.PI / 2;
        return `${(cx + Math.cos(ang) * maxR * val).toFixed(1)},${(cy + Math.sin(ang) * maxR * val).toFixed(1)}`;
      }).join(" ");
      svg.appendChild(svgEl("polygon", { points: pts, fill, stroke, "stroke-width": "2.2" }));
    };

    addPoly(blueRadar, pal.blueFill, pal.blue);
    addPoly(redRadar, pal.redFill, pal.red);
    els.compRadarContainer.appendChild(svg);
  }

  function renderReliabilityChartSvg(cal) {
    if (!els.reliabilityChartWrap) return;
    clearNode(els.reliabilityChartWrap);
    const pal = chartPalette();
    const cv = (cal && cal.cv_5fold) || {};
    const v5 = cv.v5_calibrated_decay || cv.v4_calibrated || {};
    const v3 = cv.v3_hand_tuned || {};
    const bins5 = (v5.reliability_bins || []).filter((b) => b.count >= 8);
    const bins3 = (v3.reliability_bins || []).filter((b) => b.count >= 8);
    if (!bins5.length) return;

    const W = 320;
    const H = 152;
    const padL = 32;
    const padR = 12;
    const padT = 14;
    const padB = 22;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const sx = (p) => padL + Math.max(0, Math.min(1, p)) * plotW;
    const sy = (y) => padT + (1 - Math.max(0, Math.min(1, y))) * plotH;

    const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Reliability Calibration Curve" });
    svg.appendChild(svgEl("rect", { x: padL, y: padT, width: plotW, height: plotH, rx: 4, fill: pal.bg, stroke: pal.grid, "stroke-width": "1" }));
    [0.25, 0.5, 0.75].forEach((t) => {
      svg.appendChild(svgEl("line", { x1: padL, y1: sy(t).toFixed(1), x2: padL + plotW, y2: sy(t).toFixed(1), stroke: pal.grid, "stroke-width": "0.8", opacity: "0.6" }));
      svg.appendChild(svgEl("line", { x1: sx(t).toFixed(1), y1: padT, x2: sx(t).toFixed(1), y2: padT + plotH, stroke: pal.grid, "stroke-width": "0.8", opacity: "0.6" }));
    });
    svg.appendChild(svgEl("line", { x1: sx(0), y1: sy(0), x2: sx(1), y2: sy(1), stroke: pal.gold, "stroke-width": "1.2", "stroke-dasharray": "4 3" }));

    const drawSeries = (bins, stroke, dash, dotFill) => {
      if (!bins.length) return;
      const pts = bins.map((b) => `${sx(b.mean_pred).toFixed(1)},${sy(b.empirical_wr).toFixed(1)}`).join(" ");
      const attrs = { points: pts, fill: "none", stroke, "stroke-width": "2.2" };
      if (dash) attrs["stroke-dasharray"] = dash;
      svg.appendChild(svgEl("polyline", attrs));
      bins.forEach((b) => {
        const c = svgEl("circle", { cx: sx(b.mean_pred).toFixed(1), cy: sy(b.empirical_wr).toFixed(1), r: "3.2", fill: dotFill });
        const title = svgEl("title", {});
        title.textContent = `Pred ${(b.mean_pred * 100).toFixed(1)}% -> Actual ${(b.empirical_wr * 100).toFixed(1)}% (n=${b.count})`;
        c.appendChild(title);
        svg.appendChild(c);
      });
    };

    drawSeries(bins3, pal.red, "3 3", pal.red);
    drawSeries(bins5, pal.cyan, "", pal.cyan);

    const addLbl = (x, y, txt, anchor, color) => {
      const t = svgEl("text", { x, y, fill: color || pal.label, "font-size": "8.5", "font-family": "JetBrains Mono, monospace", "text-anchor": anchor || "middle" });
      t.textContent = txt;
      svg.appendChild(t);
    };
    addLbl(padL, H - 6, "0%", "start");
    addLbl(padL + plotW / 2, H - 6, "Predicted P(Blue Win)", "middle");
    addLbl(padL + plotW, H - 6, "100%", "end");
    addLbl(padL - 4, sy(1) + 3, "1.0", "end");
    addLbl(padL - 4, sy(0.5) + 3, ".5", "end");
    addLbl(padL - 4, sy(0) + 3, "0", "end");
    addLbl(padL + 6, padT + 10, "Green: Calibrated  |  Red: Heuristic  |  Gold: Ideal", "start", pal.label);

    els.reliabilityChartWrap.appendChild(svg);
    const mb = v5.murphy_brier || {};
    const cap = el("div", "reliability-caption");
    cap.appendChild(el("span", "", `Murphy Brier: Rel ${mb.reliability ?? "--"} − Res ${mb.resolution ?? "--"} + Unc ${mb.uncertainty ?? "--"}`));
    cap.appendChild(el("span", "", `Skill: +${mb.brier_skill_score !== undefined ? (mb.brier_skill_score * 100).toFixed(1) : "--"}%`));
    els.reliabilityChartWrap.appendChild(cap);
  }

  /* Clean-Room Architectural Summoner's Rift SVG (Zero Riot Art, Clear Lanes, River & Pits!) */
  function renderSpatialHeatmapCard(sideLabel, cls, teamName, hm) {
    const pal = chartPalette();
    const card = el("div", "spatial-map-card");
    const hdr = el("div", "pane-head");
    hdr.appendChild(el("strong", cls, `${sideLabel}: ${teamName}`));
    hdr.appendChild(el("span", "mono-micro", `${hm.samples || 0} pts (${hm.scope || "PRO"})`));
    card.appendChild(hdr);

    const svg = svgEl("svg", { viewBox: "0 0 220 220", role: "img", "aria-label": `${teamName} early-game jungle pathing Rift map` });
    const defs = svgEl("defs");
    const blur = svgEl("filter", { id: `riftBlur${sideLabel}`, x: "-25%", y: "-25%", width: "150%", height: "150%" });
    blur.appendChild(svgEl("feGaussianBlur", { stdDeviation: "6" }));
    defs.appendChild(blur);
    svg.appendChild(defs);

    // Base & Jungle Quadrants
    svg.appendChild(svgEl("rect", { x: 0, y: 0, width: 220, height: 220, rx: 12, fill: pal.bg }));
    // 4 clean geometric jungle island blocks (carving Top/Mid/Bot lanes & River naturally!)
    const jBlocks = [
      "M 32 42 L 96 42 L 50 88 L 32 88 Z",
      "M 118 32 L 178 32 L 178 96 L 132 108 L 106 82 Z",
      "M 42 124 L 88 112 L 114 138 L 102 188 L 42 188 Z",
      "M 170 132 L 188 132 L 188 178 L 124 178 Z",
    ];
    jBlocks.forEach((d) => {
      svg.appendChild(svgEl("path", { d, fill: pal.jungle, stroke: pal.grid, "stroke-width": "1.2", "stroke-linejoin": "round" }));
    });

    // 3 Crisp Geometric Lanes (Top, Bot, Mid)
    svg.appendChild(svgEl("path", { d: "M 22 198 L 22 22 L 198 22", fill: "none", stroke: pal.lane, "stroke-width": "13", "stroke-linecap": "round", "stroke-linejoin": "round" }));
    svg.appendChild(svgEl("path", { d: "M 22 198 L 198 198 L 198 22", fill: "none", stroke: pal.lane, "stroke-width": "13", "stroke-linecap": "round", "stroke-linejoin": "round" }));
    svg.appendChild(svgEl("line", { x1: 28, y1: 192, x2: 192, y2: 28, stroke: pal.lane, "stroke-width": "10", "stroke-linecap": "round" }));

    // Diagonal River Channel
    svg.appendChild(svgEl("path", { d: "M 32 32 Q 110 110 188 188", fill: "none", stroke: pal.river, "stroke-width": "14", "stroke-opacity": "0.75", "stroke-linecap": "round" }));

    // Baron / Voidgrubs Pit & Dragon Pit
    svg.appendChild(svgEl("circle", { cx: 74, cy: 64, r: 10, fill: pal.bg, stroke: pal.grubs, "stroke-width": "1.8" }));
    svg.appendChild(svgEl("circle", { cx: 146, cy: 156, r: 10, fill: pal.bg, stroke: pal.drake, "stroke-width": "1.8" }));

    // Blue & Red Nexus Bases
    svg.appendChild(svgEl("circle", { cx: 24, cy: 196, r: 11, fill: pal.blueFill, stroke: pal.blue, "stroke-width": "1.8" }));
    svg.appendChild(svgEl("circle", { cx: 196, cy: 24, r: 11, fill: pal.redFill, stroke: pal.red, "stroke-width": "1.8" }));

    // Soft Blurred Real GRID Aggregate Density Hotspots
    const blobColor = sideLabel === "BLUE" ? pal.blue : pal.red;
    const heatG = svgEl("g", { filter: `url(#riftBlur${sideLabel})` });
    (hm.hotspots || []).forEach((pt) => {
      const cx = (14 + Number(pt.x) * 192).toFixed(1);
      const cy = (14 + Number(pt.y) * 192).toFixed(1);
      const r = (9 + Number(pt.w) * 16).toFixed(1);
      const op = (0.28 + Number(pt.w) * 0.56).toFixed(2);
      heatG.appendChild(svgEl("circle", { cx, cy, r, fill: blobColor, "fill-opacity": op }));
    });
    svg.appendChild(heatG);

    // Crisp Hotspot Center Pins with Tooltips
    (hm.hotspots || []).forEach((pt) => {
      const cx = (14 + Number(pt.x) * 192).toFixed(1);
      const cy = (14 + Number(pt.y) * 192).toFixed(1);
      const dot = svgEl("circle", { cx, cy, r: "3.5", fill: blobColor, stroke: pal.bg, "stroke-width": "1.2" });
      const title = svgEl("title", {});
      title.textContent = `Zone density: ${pt.share_pct}% of early jungle pathing`;
      dot.appendChild(title);
      svg.appendChild(dot);
    });

    const lbl = (x, y, txt, col) => {
      const t = svgEl("text", { x, y, fill: col, "font-size": "8.5", "font-weight": "700", "font-family": "Plus Jakarta Sans, sans-serif", "text-anchor": "middle" });
      t.textContent = txt;
      svg.appendChild(t);
    };
    lbl(74, 49, "GRUBS", pal.grubs);
    lbl(146, 177, "DRAKE", pal.drake);
    lbl(24, 199, "B", pal.blue);
    lbl(196, 27, "R", pal.red);
    card.appendChild(svg);

    const kpi = el("div", "spatial-kpi-strip");
    kpi.appendChild(el("span", "", `Top/Grubs: ${hm.topside_grubs_pct ?? 50}%`));
    kpi.appendChild(el("span", "", `Bot/Drake: ${hm.botside_drake_pct ?? 50}%`));
    kpi.appendChild(el("span", "", `River: ${hm.river_contest_pct ?? 0}%`));
    kpi.appendChild(el("span", "", `Invade: ${hm.invade_pct ?? 0}%`));
    card.appendChild(kpi);
    return card;
  }

  function renderPinchMeter(cal, blueName, redName) {
    if (!els.pinchMeterBox) return;
    clearNode(els.pinchMeterBox);
    const pm = (cal && cal.fearless_pinch_meter) || {};
    const bp = pm.blue || { pinch_index: 0, severity: "STABLE", pinched_roles: [] };
    const rp = pm.red || { pinch_index: 0, severity: "STABLE", pinched_roles: [] };

    els.pinchMeterBox.appendChild(
      el("div", "mono-gold", `Game ${pm.game_number || 1} Fearless Pinch Index (${pm.global_locked_count || 0} global picks locked)`)
    );
    [
      { name: blueName, cls: "blue-text", fillCls: "pinch-fill-blue", d: bp },
      { name: redName, cls: "red-text", fillCls: "pinch-fill-red", d: rp },
    ].forEach(({ name, cls, fillCls, d }) => {
      const row = el("div", "pinch-bar-row");
      row.appendChild(el("span", cls, name.slice(0, 14)));
      const track = el("div", "pinch-track");
      const fill = el("div", fillCls);
      fill.style.width = `${Math.max(4, Math.min(100, d.pinch_index || 0))}%`;
      track.appendChild(fill);
      row.appendChild(track);
      row.appendChild(el("span", "mono-micro", `${d.pinch_index || 0}/100 ${d.severity || ""}`));
      els.pinchMeterBox.appendChild(row);
    });

    const rates = (cal && cal.game_number_side_rates) || {};
    const pills = el("div", "side-shift-pills");
    ["G1", "G2", "G3", "G4-5"].forEach((k) => {
      if (rates[k]) {
        pills.appendChild(
          el("span", "side-shift-pill", `${k}: Blue ${rates[k].blue_win_rate_pct}% (n=${rates[k].games})`)
        );
      }
    });
    if (pills.childNodes.length) els.pinchMeterBox.appendChild(pills);
  }

  function renderCompTab(council) {
    const cd = council.comp_diagnostics || {};
    const b = cd.blue || {};
    const r = cd.red || {};
    const cal = council.calibrated_eval || {};
    renderCompRadarSvg(b.radar, r.radar);

    if (els.spatialHeatmapRow) {
      clearNode(els.spatialHeatmapRow);
      const sh = cal.spatial_heatmaps || {};
      if (sh.blue) els.spatialHeatmapRow.appendChild(renderSpatialHeatmapCard("BLUE", "blue-text", b.team_name || "Blue", sh.blue));
      if (sh.red) els.spatialHeatmapRow.appendChild(renderSpatialHeatmapCard("RED", "red-text", r.team_name || "Red", sh.red));
    }
    renderPinchMeter(cal, b.team_name || "Blue", r.team_name || "Red");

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
        col.appendChild(el("div", "vuln-item", `${v.severity} Gap: ${v.label} → ${v.exploit}`));
      });
      (data.strengths || []).forEach((s) => {
        col.appendChild(el("div", "strength-item", `Strength: ${s}`));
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
          `${label}: ${item.team_name} (G1–2: ${item.early_win_rate_pct}% [n=${item.early_games_count}] → G3–5: ${item.late_win_rate_pct}% [n=${item.late_games_count}])`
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
    const aggPriors = (council.calibrated_eval && council.calibrated_eval.aggregate_macro_priors) || {};
    [
      { label: "BLUE", cls: "blue-text", m: mm.blue || {}, agg: aggPriors.blue || null },
      { label: "RED", cls: "red-text", m: mm.red || {}, agg: aggPriors.red || null },
    ].forEach(({ label, cls, m, agg }) => {
      const card = el("div", "macro-card");
      card.appendChild(el("strong", cls, `${label}: ${m.team_name || ""}`));
      const metrics = [
        ["Verified Record", `${m.wins || 0}W/${m.games_played || 0}G (${m.win_rate_pct || 0}%)`],
        ["Confidence Floor (Wilson)", `${m.wilson_lower_pct || 0}%`],
        ["2026 Feats of Strength", `${m.feats_of_strength_rate_pct || 0}%`],
        ["Avg Gold Diff @15", `${Number(m.avg_gold_diff_15 || 0) >= 0 ? "+" : ""}${m.avg_gold_diff_15 || 0}`],
        ["Avg Voidgrubs / Dragons", `${m.avg_voidgrubs || 0} / ${m.avg_dragons || 0}`],
        ["Blue / Red Win Rate", `${m.blue_win_rate_pct || 0}% / ${m.red_win_rate_pct || 0}%`],
      ];
      metrics.forEach(([k, v]) => {
        const row = el("div", "macro-row");
        row.appendChild(el("span", "muted-note", k));
        row.appendChild(el("strong", "mono-micro", v));
        card.appendChild(row);
      });
      if (agg && agg.games > 0) {
        const gdSign = Number(agg.avg_gd15 || 0) >= 0 ? "+" : "";
        card.appendChild(
          el(
            "div",
            "macro-agg-banner",
            `1,697-Game Pro Benchmark (n=${agg.games}G): WR ${(agg.eb_wr * 100).toFixed(1)}% · GD@15 ${gdSign}${agg.avg_gd15} · Grubs ${agg.avg_voidgrubs} · Drakes ${agg.avg_dragons}`
          )
        );
      }
      els.macroComparison.appendChild(card);
    });
  }

  function renderAll(bundle) {
    state.bundle = bundle;
    const { session, council, audit_chain } = bundle;
    els.auditChainBadge.textContent = `SHA-256: ${audit_chain.valid ? "OK" : "TAMPER"} (${audit_chain.entries})`;
    els.auditChainBadge.className = `sd-chip ${audit_chain.valid ? "chip-ok" : "chip-danger"}`;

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
      els.whatIfOutput.textContent = "Click 'Simulate Top 2' to project role-pool shrinkage across upcoming turns.";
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
      const steps = sim.applied_steps.map((s) => `#${s.order} ${s.side} ${s.action_type}: ${s.champion}`).join(" → ");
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

    // Quick Vault jump from header series bar
    if (els.vaultQuickJumpBtn) {
      els.vaultQuickJumpBtn.addEventListener("click", () => {
        switchTab("rosters");
        const deck = document.querySelector(".analytics-deck");
        if (deck) deck.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    }

    // 1-Click Light Studio / LCK Dark Theme Toggle
    if (els.themeToggleBtn) {
      els.themeToggleBtn.addEventListener("click", () => {
        state.lightTheme = !state.lightTheme;
        document.body.classList.toggle("theme-light", state.lightTheme);
        els.themeToggleBtn.setAttribute("aria-pressed", String(state.lightTheme));
        els.themeToggleLabel.textContent = state.lightTheme ? "LCK Dark" : "Light Studio";
        if (state.bundle) {
          renderCouncilTab(state.bundle.council);
          renderCompTab(state.bundle.council);
        }
      });
    }

    // Data & Tools Popover
    if (els.dataToolsBtn && els.dataToolsPopover) {
      els.dataToolsBtn.addEventListener("click", (ev) => {
        ev.stopPropagation();
        const open = els.dataToolsPopover.classList.contains("hidden");
        els.dataToolsPopover.classList.toggle("hidden", !open);
        els.dataToolsBtn.setAttribute("aria-expanded", String(open));
      });
      document.addEventListener("click", (ev) => {
        if (!els.dataToolsPopover.contains(ev.target) && ev.target !== els.dataToolsBtn) {
          els.dataToolsPopover.classList.add("hidden");
          els.dataToolsBtn.setAttribute("aria-expanded", "false");
        }
      });
    }

    // Trait Quick Filter Pills
    if (els.traitFilters) {
      els.traitFilters.addEventListener("click", (ev) => {
        const btn = ev.target.closest("button[data-trait]");
        if (!btn) return;
        state.traitFilter = btn.dataset.trait;
        els.traitFilters.querySelectorAll("button[data-trait]").forEach((b) => {
          b.classList.toggle("active", b.dataset.trait === state.traitFilter);
        });
        renderChampionGrid();
      });
    }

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
      if (e.key === "Escape" && els.dataToolsPopover) {
        els.dataToolsPopover.classList.add("hidden");
        els.dataToolsBtn.setAttribute("aria-expanded", "false");
      } else if (e.key === "/" && !typing) {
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
      // Open directly on 3v4 Mid-Draft (7/10 locked) OR Game 2 Fearless so coaches immediately see rich stage action!
      await createSession({ presetGame2: true });
    } catch (err) {
      showError(`Failed to boot Draft Stage: ${err.message}`);
    }
  }

  boot();
})();
