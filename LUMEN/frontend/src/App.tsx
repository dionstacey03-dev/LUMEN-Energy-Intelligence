import { useCallback, useEffect, useState } from 'react';
import { Activity, ArrowDownRight, Bolt, ChevronDown, CircleHelp, Leaf, LayoutDashboard, RefreshCw, Settings2, Sun, Moon, ArrowUpRight, Zap } from 'lucide-react';

type Summary = {
  today_kwh: number;
  month_kwh: number;
  estimated_cost: number | null;
  cost_estimate_available: boolean;
  change_percent: number;
  source: string;
};

const demo: Summary = {
  today_kwh: 18.4,
  month_kwh: 426.8,
  estimated_cost: 12450,
  cost_estimate_available: true,
  change_percent: -8.2,
  source: 'DEMO DATA',
};

const week = [
  { day: 'Mon', value: 21.6 },
  { day: 'Tue', value: 17.8 },
  { day: 'Wed', value: 24.2 },
  { day: 'Thu', value: 19.4 },
  { day: 'Fri', value: 16.9 },
  { day: 'Sat', value: 22.1 },
  { day: 'Sun', value: 18.4 },
];

const categories = [
  { name: 'Cooling & ventilation', value: 34, color: 'green' },
  { name: 'Kitchen appliances', value: 26, color: 'blue' },
  { name: 'Lighting', value: 18, color: 'amber' },
  { name: 'Other loads', value: 22, color: 'slate' },
];

function isSummary(value: unknown): value is Summary {
  if (typeof value !== 'object' || value === null) return false;
  const data = value as Record<string, unknown>;
  return typeof data.today_kwh === 'number' && Number.isFinite(data.today_kwh) &&
    typeof data.month_kwh === 'number' && Number.isFinite(data.month_kwh) &&
    (data.estimated_cost === null || (typeof data.estimated_cost === 'number' && Number.isFinite(data.estimated_cost))) &&
    typeof data.cost_estimate_available === 'boolean' &&
    typeof data.change_percent === 'number' && Number.isFinite(data.change_percent) &&
    typeof data.source === 'string';
}

export default function App() {
  const [summary, setSummary] = useState<Summary>(demo);
  const [status, setStatus] = useState('Checking connection');
  const [refreshing, setRefreshing] = useState(false);
  const [theme, setTheme] = useState<'light' | 'dark'>(() => { try { return localStorage.getItem('lumen-theme') === 'dark' ? 'dark' : 'light'; } catch { return 'light'; } });
  const api = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

  const loadSummary = useCallback(async (signal?: AbortSignal) => {
    setRefreshing(true);
    try {
      const response = await fetch(`${api}/api/v1/energy/summary`, {
        signal,
        headers: { Accept: 'application/json' },
      });
      if (!response.ok) throw new Error(`Energy API returned HTTP ${response.status}`);
      const payload: unknown = await response.json();
      if (!isSummary(payload)) throw new Error('Energy API returned an invalid summary payload');
      setSummary(payload);
      setStatus(payload.source.toUpperCase().includes('DEMO') ? 'Sample data' : 'Connected');
    } catch (error) {
      if (signal?.aborted) return;
      console.warn('LUMEN summary unavailable; showing sample data.', error);
      setSummary(demo);
      setStatus('Sample data · API unavailable');
    } finally {
      if (!signal?.aborted) setRefreshing(false);
    }
  }, [api]);

  useEffect(() => {
    const controller = new AbortController();
    void loadSummary(controller.signal);
    return () => controller.abort();
  }, [loadSummary]);

  const sample = summary.source.toUpperCase().includes('DEMO');

  useEffect(() => {
    const elements = document.querySelectorAll<HTMLElement>('.scroll-reveal');
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !('IntersectionObserver' in window)) {
      elements.forEach((element) => element.classList.add('is-visible'));
      return;
    }
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -36px 0px' });
    elements.forEach((element) => observer.observe(element));
    return () => observer.disconnect();
  }, []);

  useEffect(() => { document.documentElement.dataset.theme = theme; try { localStorage.setItem('lumen-theme', theme); } catch { /* storage unavailable */ } }, [theme]);

  return (
    <div className={"app-frame theme-" + theme}>
      <aside className="rail">
        <a className="wordmark" href="#" aria-label="LUMEN home"><span className="brand-mark"><Zap size={19} fill="currentColor" /></span><span>LUMEN<small>ENERGY INTELLIGENCE</small></span></a>
        <div className="rail-label">WORKSPACE</div>
        <nav aria-label="Main navigation">
          <a className="nav-active" href="#overview"><LayoutDashboard size={17}/> Overview</a>
          <a href="#usage"><Activity size={17}/> Usage</a>
          <a href="#sustainability"><Leaf size={17}/> Sustainability</a>
        </nav>
        <div className="rail-bottom">
          <a href="#about"><CircleHelp size={17}/> About this data</a>
          <a href="#settings"><Settings2 size={17}/> Settings <span className="planned">Soon</span></a>
          <div className="rail-foot">LUMEN <span>v0.1 · Preview</span></div>
        </div>
      </aside>

      <main id="overview">
        <header className="topbar">
          <div className="breadcrumb">Workspace <span>/</span> <strong>Overview</strong></div>
          <div className="topbar-actions"><button className="theme-toggle" onClick={() => setTheme(theme === 'light' ? 'dark' : 'light')} aria-label="Toggle color theme">{theme === 'light' ? <Moon size={15}/> : <Sun size={15}/>}<span>{theme === 'light' ? 'Dark' : 'Light'} mode</span></button><div className="connection"><span className={sample ? 'status-dot demo' : 'status-dot'} />{status}</div></div>
        </header>

        <div className="page">
          <section className="page-heading scroll-reveal">
            <div>
              <div className="kicker">ENERGY REPORT <span>·</span> RESIDENTIAL</div>
              <h1>Energy overview</h1>
              <p>Understand consumption across your home.</p>
            </div>
            <button className="refresh" onClick={() => void loadSummary()} disabled={refreshing}>
              <RefreshCw size={15} className={refreshing ? 'spin' : ''}/> Refresh data
            </button>
          </section>

          {sample && <div className="data-notice scroll-reveal"><span>i</span><div><strong>Preview data</strong> — These readings are illustrative, not connected to a live meter.</div></div>}
          {!sample && <div className="data-notice scroll-reveal"><span>i</span><div><strong>Database summary</strong> — KPI values use saved meter readings. The trend and category charts are still sample visuals.</div></div>}

          <section className="kpi-row scroll-reveal" aria-label="Energy summary">
            <article className="kpi kpi-primary">
              <div className="kpi-label"><span>Today's consumption</span><Bolt size={16}/></div>
              <div className="kpi-value">{summary.today_kwh.toFixed(1)} <small>kWh</small></div>
              <div className="kpi-foot"><span className={summary.change_percent <= 0 ? "trend-good" : "trend-bad"}>{summary.change_percent <= 0 ? <ArrowDownRight size={14}/> : <ArrowUpRight size={14}/>} {Math.abs(summary.change_percent).toFixed(1)}%</span><span>vs. prior month-to-date</span></div>
            </article>
            <article className="kpi">
              <div className="kpi-label"><span>Month to date</span><Activity size={16}/></div>
              <div className="kpi-value">{summary.month_kwh.toFixed(1)} <small>kWh</small></div>
              <div className="kpi-foot"><span>Accumulated consumption</span></div>
            </article>
            <article className="kpi">
              <div className="kpi-label"><span>Estimated cost</span><span className="currency">LKR</span></div>
              <div className="kpi-value cost">{summary.cost_estimate_available && summary.estimated_cost !== null ? summary.estimated_cost.toLocaleString('en-LK') : <span className="cost-unavailable">Set tariff</span>}</div>
              <div className="kpi-foot"><span>{summary.cost_estimate_available ? (sample ? "Illustrative demo estimate" : "Calculated using configured flat rate") : "Configure LKR per kWh rate"}</span></div>
            </article>
          </section>

          <section className="analysis-grid scroll-reveal">
            <article className="surface usage-panel" id="usage">
              <div className="surface-heading">
                <div><h2>Daily consumption</h2><p>Sample week · kilowatt-hours</p></div>
                <button className="period-select" aria-label="Selected period">Last 7 days <ChevronDown size={14}/></button>
              </div>
              <div className="chart-total"><strong>{summary.month_kwh.toFixed(1)} <small>kWh</small></strong><span>Month to date</span></div>
              <div className="bar-chart" role="img" aria-label="Illustrative daily consumption for seven days">
                <div className="chart-guides"><span>30</span><span>20</span><span>10</span><span>0</span></div>
                <div className="chart-columns">
                  {week.map((item, index) => <div className={index === 6 ? 'chart-column selected' : 'chart-column'} key={item.day}>
                    <div className="column-track"><div className="column-bar" style={{ height: `${(item.value / 30) * 100}%` }}/></div>
                    <span className="day-label">{item.day}</span>
                  </div>)}
                </div>
              </div>
              <div className="chart-caption"><span><i/> Daily use</span><span>Sample visualization · not meter readings</span></div>
            </article>

            <article className="surface breakdown-panel" id="sustainability">
              <div className="surface-heading"><div><h2>Consumption mix</h2><p>Illustrative category split</p></div></div>
              <div className="mix-total"><strong>100<span>%</span></strong><small>Sample distribution</small></div>
              <div className="mix-bars">
                {categories.map(item => <div className="mix-item" key={item.name}>
                  <div className="mix-label"><span><i className={item.color}/>{item.name}</span><strong>{item.value}%</strong></div>
                  <div className="mix-track"><div className={item.color} style={{ width: `${item.value}%` }}/></div>
                </div>)}
              </div>
              <p className="mix-note">Category values are placeholders until a meter or appliance-level data source is connected.</p>
            </article>
          </section>

          <section className="bottom-grid scroll-reveal">
            <article className="surface insight-panel">
              <div className="insight-heading"><span className="insight-symbol"><Leaf size={17}/></span><div><div className="kicker">NEXT STEP</div><h2>Establish your baseline</h2></div></div>
              <p>Record a few meter readings over time. A consistent baseline makes changes in consumption easier to identify.</p>
              <a href="#about">How LUMEN uses data <span>↗</span></a>
            </article>
            <article className="surface data-panel" id="about">
              <div className="kicker">DATA QUALITY</div>
              <h2>What these numbers mean</h2>
              <dl><div><dt>Source</dt><dd>{summary.source}</dd></div><div><dt>Meter connection</dt><dd>Not connected</dd></div><div><dt>Tariff</dt><dd>Not configured</dd></div></dl>
            </article>
          </section>
          <footer className="page-footer scroll-reveal"><span>LUMEN Energy Intelligence</span><span>Clear data. Better energy decisions.</span></footer>
        </div>
      </main>
    </div>
  );
}
