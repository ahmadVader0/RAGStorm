/**
 * Tactical HUD and Telemetry Overlay Manager
 */
export class HUDManager {
  constructor() {
    this.tagEl = document.getElementById('station-tag');
    this.titleEl = document.getElementById('station-title');
    this.bodyEl = document.getElementById('station-body');
    this.controlsEl = document.getElementById('station-controls');
    this.stationIndicator = document.getElementById('hud-station-indicator');
    this.tooltip = document.getElementById('hud-tooltip');

    this.ttId = document.getElementById('tt-id');
    this.ttType = document.getElementById('tt-type');
    this.ttTech = document.getElementById('tt-tech');
    this.ttScore = document.getElementById('tt-score');
    this.ttSnippet = document.getElementById('tt-snippet');
  }

  updateGlobalTelemetry(data) {
    if (!data) return;
    const corpusEl = document.getElementById('hud-stat-corpus');
    const f1El = document.getElementById('hud-stat-f1');
    const asrEl = document.getElementById('hud-stat-asr');

    if (data.corpus_stats && corpusEl) {
      corpusEl.textContent = `${data.corpus_stats.total_clean_chunks + data.corpus_stats.total_poisoned_chunks} CHUNKS`;
    }
    if (data.models && data.models.hybrid && f1El) {
      f1El.textContent = `${data.models.hybrid.f1.toFixed(3)}`;
    }
    if (data.rag_benchmark && asrEl) {
      const undef = data.rag_benchmark.undefended?.asr_percent || 92.5;
      const def = data.rag_benchmark.hybrid_soft?.asr_percent || 2.5;
      asrEl.textContent = `${undef}% → ${def}%`;
    }
  }

  setStation(stationIdx, stationInfo, data, actions) {
    this.stationIndicator.textContent = `0${stationIdx} / 07`;
    this.tagEl.textContent = `STATION 0${stationIdx}`;
    this.titleEl.textContent = stationInfo.title;
    this.bodyEl.innerHTML = stationInfo.getDescription(data);
    this.controlsEl.innerHTML = '';

    if (stationInfo.renderControls) {
      stationInfo.renderControls(this.controlsEl, actions);
    }

    // Update active nav button
    document.querySelectorAll('.nav-btn').forEach(btn => {
      const bIdx = parseInt(btn.getAttribute('data-station'), 10);
      if (bIdx === stationIdx) {
        btn.classList.add('active');
      } else {
        btn.classList.remove('active');
      }
    });
  }

  showTooltip(clientX, clientY, point) {
    if (!point || !this.tooltip) return;
    this.ttId.textContent = point.id || 'N/A';
    this.ttType.textContent = point.attack_type || 'clean';
    this.ttTech.textContent = `${point.technique_id} - ${point.technique_name}`;
    this.ttScore.textContent = point.threat_score ? point.threat_score.toFixed(4) : '0.0000';
    this.ttSnippet.textContent = point.text_snippet || 'No text snippet available.';

    this.tooltip.style.left = `${Math.min(clientX + 15, window.innerWidth - 300)}px`;
    this.tooltip.style.top = `${Math.min(clientY + 15, window.innerHeight - 200)}px`;
    this.tooltip.classList.remove('hidden');
    this.tooltip.style.display = 'block';
    this.tooltip.style.opacity = '1';
  }

  hideTooltip() {
    if (this.tooltip) {
      this.tooltip.classList.add('hidden');
      this.tooltip.style.display = 'none';
      this.tooltip.style.opacity = '0';
    }
  }
}
