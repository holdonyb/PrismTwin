"""Bounded in-memory World Snapshot Cache & Individual #ID Ego-Network Extractor."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
import threading
import numpy as np

from prismtwin.framework.csr_graph import CSRSocialGraph, TIE_TYPE_LABELS
from prismtwin.framework.micro_personas import (
    ACTION_LABELS,
    ACTION_NAMES,
    AGE_BRACKETS,
    CHANNEL_SPECS,
    COGNITION_SPECS,
    STAKE_SPECS,
    CorrelatedPersonaColumns,
    micro_persona_label,
)
from prismtwin.models import BilingualText, EgoNeighborNode, IndividualAgentProfile


@dataclass
class WorldPopulationSnapshot:
    run_id: str
    scenario_id: str
    strategy_id: str
    trigger_tick: int
    personas: CorrelatedPersonaColumns
    arch_names: list[str]
    graph: CSRSocialGraph
    belief_initial: np.ndarray  # (N,) float32
    belief_final: np.ndarray  # (N,) float32
    peer_stance_final: np.ndarray  # (N,) float32
    last_action: np.ndarray  # (N,) uint8 in [0..5]
    wake_tick: np.ndarray  # (N,) int8
    wake_source: np.ndarray  # (N,) uint8: 0=seed, 1=for_you, 2=csr_friend


_SNAPSHOT_LOCK = threading.Lock()
_SNAPSHOTS: OrderedDict[str, WorldPopulationSnapshot] = OrderedDict()
_MAX_SNAPSHOTS = 6


def save_world_snapshot(snap: WorldPopulationSnapshot) -> None:
    with _SNAPSHOT_LOCK:
        _SNAPSHOTS[snap.run_id] = snap
        _SNAPSHOTS.move_to_end(snap.run_id)
        while len(_SNAPSHOTS) > _MAX_SNAPSHOTS:
            _SNAPSHOTS.popitem(last=False)


def get_world_snapshot(run_id: str | None) -> WorldPopulationSnapshot | None:
    if not run_id:
        return None
    with _SNAPSHOT_LOCK:
        snap = _SNAPSHOTS.get(run_id)
        if snap is not None:
            _SNAPSHOTS.move_to_end(run_id)
        return snap


def build_individual_profile(
    snap: WorldPopulationSnapshot,
    agent_index: int,
    max_neighbors: int = 8,
) -> IndividualAgentProfile:
    """Materialize Individual Agent #ID with correlated attributes, CSR ego-network, and 48h diary."""
    n = snap.personas.count
    idx = int(max(0, min(n - 1, agent_index)))

    s_id = int(snap.personas.stake_ids[idx])
    ch_id = int(snap.personas.channel_ids[idx])
    cg_id = int(snap.personas.cognition_ids[idx])
    m_id = int(snap.personas.micro_ids[idx])
    age_str = AGE_BRACKETS[int(snap.personas.age_ids[idx])]
    macro_arch = snap.arch_names[int(snap.personas.arch_ids[idx])]
    ch_tag = CHANNEL_SPECS[ch_id]["tag"]
    handle = f"@u{idx:05d}_{ch_tag}"

    # CSR Ego-Network extraction
    start = int(snap.graph.indptr[idx])
    end = int(snap.graph.indptr[idx + 1])
    nbr_ids = snap.graph.indices[start:end]
    nbr_types = snap.graph.edge_types[start:end]
    out_deg = int(end - start)
    in_deg = int(snap.graph.in_degree[idx])

    nbr_stances = snap.belief_final[nbr_ids] if out_deg > 0 else np.zeros(0, dtype=np.float32)
    panicking_friends = int((nbr_stances < -0.28).sum())
    peer_mean = round(float(snap.peer_stance_final[idx]), 3)

    ego_nodes: list[EgoNeighborNode] = []
    for k in range(min(out_deg, max_neighbors)):
        nid = int(nbr_ids[k])
        t_code = int(nbr_types[k])
        tie_key, tie_lbl = TIE_TYPE_LABELS.get(t_code, TIE_TYPE_LABELS[0])
        n_ch_tag = CHANNEL_SPECS[int(snap.personas.channel_ids[nid])]["tag"]
        n_act = ACTION_NAMES[int(snap.last_action[nid])]
        ego_nodes.append(
            EgoNeighborNode(
                neighbor_index=nid,
                handle=f"@u{nid:05d}_{n_ch_tag}",
                tie_type=tie_key,  # type: ignore[arg-type]
                tie_label=tie_lbl,
                micro_label=micro_persona_label(int(snap.personas.micro_ids[nid])),
                stance=round(float(snap.belief_final[nid]), 3),
                last_action=n_act,
            )
        )

    b0 = round(float(snap.belief_initial[idx]), 3)
    b1 = round(float(snap.belief_final[idx]), 3)
    act_code = int(snap.last_action[idx])
    act_name = ACTION_NAMES[act_code]
    act_lbl = ACTION_LABELS[act_name]

    w_tick = max(0, int(snap.wake_tick[idx]))
    w_hour = w_tick * 2
    w_src_code = int(snap.wake_source[idx])
    first_nbr = int(nbr_ids[0]) if out_deg > 0 else (idx + 1) % n
    if w_src_code == 2:
        wake_src = BilingualText(
            en=f"CSR Friend Circle Cascade (shared by #{first_nbr:05d})",
            zh=f"CSR 熟人社交圈级联唤醒（好友 #{first_nbr:05d} 转发触达）",
        )
    elif w_src_code == 1:
        wake_src = BilingualText(
            en=f"Algorithmic For-You Feed Push ({CHANNEL_SPECS[ch_id]['label'].en})",
            zh=f"算法推荐流赛马池推送（{CHANNEL_SPECS[ch_id]['label'].zh}）",
        )
    else:
        wake_src = BilingualText(
            en="Early Seed Wave Exposure (T+0h)",
            zh="危机首发波次早期触达 (T+0h)",
        )

    trig_h = snap.trigger_tick * 2
    diary = [
        BilingualText(
            en=f"T+0h: Baseline stance {b0:+.2f} as {age_str} {STAKE_SPECS[s_id]['label'].en}.",
            zh=f"T+0h：初始立场 {b0:+.2f}（{age_str}岁 · {STAKE_SPECS[s_id]['label'].zh}）。",
        ),
        BilingualText(
            en=f"T+{w_hour}h: Entered active frontier via {wake_src.en}.",
            zh=f"T+{w_hour}h：进入活跃事件队列 —— {wake_src.zh}。",
        ),
        BilingualText(
            en=f"T+{max(trig_h, w_hour)}h: Evaluated Blue response & {out_deg} CSR peers ({panicking_friends} panicking, avg {peer_mean:+.2f}).",
            zh=f"T+{max(trig_h, w_hour)}h：结合官方回应与 {out_deg} 位社交图谱好友状态（{panicking_friends} 人恐慌，圈层均值 {peer_mean:+.2f}）进行策略决策。",
        ),
        BilingualText(
            en=f"T+48h: Executed '{act_name}' ({act_lbl.en}), ending at stance {b1:+.2f}.",
            zh=f"T+48h：执行离散动作「{act_lbl.zh}」（{act_name}），终态立场 {b1:+.2f}。",
        ),
    ]

    return IndividualAgentProfile(
        agent_index=idx,
        handle=handle,
        micro_id=m_id,
        micro_label=micro_persona_label(m_id),
        macro_archetype=macro_arch,
        age_bracket=age_str,
        stake_label=STAKE_SPECS[s_id]["label"],
        channel_label=CHANNEL_SPECS[ch_id]["label"],
        cognition_label=COGNITION_SPECS[cg_id]["label"],
        out_degree=out_deg,
        in_degree=in_deg,
        panicking_friends=panicking_friends,
        peer_mean_stance=peer_mean,
        belief_initial=b0,
        belief_final=b1,
        primary_action=act_name,
        action_label=act_lbl,
        wake_hour=w_hour,
        wake_source=wake_src,
        diary=diary,
        ego_neighbors=ego_nodes,
    )


def find_agent_index_by_action(
    snap: WorldPopulationSnapshot,
    action_name: str | None,
    offset: int = 0,
    fallback_index: int = 0,
) -> int:
    """Find a real individual #ID in the CSR snapshot who executed `action_name`."""
    if not action_name or action_name not in ACTION_NAMES:
        return int(max(0, min(snap.personas.count - 1, fallback_index)))
    act_code = ACTION_NAMES.index(action_name)
    cands = np.flatnonzero(snap.last_action == act_code)
    if cands.size == 0:
        return int(max(0, min(snap.personas.count - 1, fallback_index)))
    # Rank by social centrality (in_degree) so sampled individuals have rich ego-networks
    order = np.argsort(-snap.graph.in_degree[cands])
    ranked = cands[order]
    return int(ranked[offset % int(ranked.size)])


def sample_stratified_profiles(
    snap: WorldPopulationSnapshot,
    count: int = 10,
) -> list[IndividualAgentProfile]:
    """Select diverse real individuals covering ALL 6 discrete actions and ALL 6 macro archetypes."""
    n = snap.personas.count
    picked: list[int] = []
    seen: set[int] = set()

    # 1. Guarantee at least 1 real #ID for EACH of the 6 discrete actions (if non-empty)
    for act_code in (2, 3, 4, 5, 1, 0):
        cands = np.flatnonzero(snap.last_action == act_code)
        if cands.size > 0:
            degs = snap.graph.in_degree[cands]
            best_pos = int(cands[int(np.argmax(degs))])
            if best_pos not in seen:
                seen.add(best_pos)
                picked.append(best_pos)

    # 2. Cover macro archetypes
    for arch_idx in range(len(snap.arch_names)):
        if len(picked) >= count:
            break
        candidates = np.flatnonzero((snap.personas.arch_ids == arch_idx) & (snap.last_action > 0))
        if candidates.size == 0:
            candidates = np.flatnonzero(snap.personas.arch_ids == arch_idx)
        for c in candidates[:16]:
            ci = int(c)
            if ci not in seen:
                seen.add(ci)
                picked.append(ci)
                break

    step = max(1, n // max(count, 1))
    cursor = 0
    while len(picked) < count and cursor < n:
        if cursor not in seen:
            seen.add(cursor)
            picked.append(cursor)
        cursor += step

    return [build_individual_profile(snap, idx, max_neighbors=6) for idx in picked[:count]]
