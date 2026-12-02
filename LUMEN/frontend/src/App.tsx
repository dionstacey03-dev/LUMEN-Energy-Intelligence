import { useEffect, useState, type ReactNode } from 'react';
import {
  Activity, ArrowDownRight, ArrowUpRight, BatteryCharging, Bell, Bolt,
  ChevronDown, CloudSun, Gauge, Leaf, LayoutDashboard, Lightbulb,
  Settings2, Sparkles, Zap,
} from 'lucide-react';

type Summary = {
  today_kwh: number;
  month_kwh: number;
  estimated_cost: number;
  change_percent: number;
  source: string;
};

const demo: Summary = {
  today_kwh: 18.4,
  month_kwh: 426.8,
  estimated_cost: 12450,
  change_percent: -8.2,
  source: 'DEMO DATA',
};

const trend = [36, 51, 43, 68, 57, 77, 61, 48, 70, 85, 62, 72];

function isSummary(value: unknown): value is Summary {
  if (typeof value !== 'object' || value === null) return false;
  const data = value as Record<string, unknown>;
  return (
    typeof data.today_kwh === 'number' && Number.isFinite(data.today_kwh) &&
    typeof data.month_kwh === 'number' && Number.isFinite(data.month_kwh) &&
    typeof data.estimated_cost === 'number' && Number.isFinite(data.estimated_cost) &&
    typeof data.change_percent === 'number' && Number.isFinite(data.change_percent) &&
    typeof data.source === 'string'
  );
}

export default function App() {
  const [s, setS] = useState<Summary>(demo);
  const [status, setStatus] = useState('checking');
  const api = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

  useEffect(() => {
    const controller = new AbortController();

    async function loadSummary() {
      try {
        const response = await fetch(`${api}/api/v1/energy/summary`, {
          signal: controller.signal,
          headers: { Accept: 'application/json' },
        });
        if (!response.ok) {
          throw new Error(`Energy API returned HTTP ${response.status}`);
        }

        const payload: unknown = await response.json();
        if (!isSummary(payload)) {
          throw new Error('Energy API returned an invalid summary payload');
        }

        setS(payload);
        setStatus(payload.source.toUpperCase().includes('DEMO') ? 'Demo data' : 'API connected');
      } catch (error) {
        if (controller.signal.aborted) return;
        console.warn('LUMEN could not load the energy summary; showing demo data.', error);
        setS(demo);
        setStatus('Demo mode · API unavailable');
      }
    }

    void loadSummary();
    return () => controller.abort();
  }, [api]);

  return <div className="shell"><aside className="sidebar"><div className="brand"><div className="mark"><Zap fill="currentColor"/></div><div><b>LUMEN</b><small>ENERGY INTELLIGENCE</small></div></div><div className="site">● &nbsp; Riverside Residence <ChevronDown size={14}/></div><label>WORKSPACE</label><nav><a className="active"><LayoutDashboard/> Overview</a><a><Activity/> Energy usage</a><a><BatteryCharging/> Devices</a><a><Leaf/> Sustainability</a><a><Lightbulb/> Insights <span className="count">3</span></a></nav><div className="side-bottom"><a><Settings2/> Settings</a><div className="profile"><span>DS</span><div><b>Dion Stacey</b><small>Personal workspace</small></div></div></div></aside>
<main><header><span>Workspace / <b>Overview</b></span><div className="head-right"><i/> {status} <button aria-label="Notifications"><Bell/></button><span className="avatar">DS</span></div></header><section className="content"><div className="welcome"><div><small className="eyebrow">● ENERGY OVERVIEW <em>{s.source}</em></small><h1>Good evening, Dion<span>.</span></h1><p>Your energy story, clearly illuminated.</p></div><button className="period">Last 30 days <ChevronDown/></button></div>
<section className="hero"><div className="hero-copy"><small><Sparkles/> YOUR ENERGY SNAPSHOT</small><h2>Make every<br/>watt <em>count.</em></h2><p>Small changes in everyday usage can make a meaningful difference over time.</p><button>Explore energy insights <ArrowUpRight/></button></div><div className="energy-orb"><div className="orb-ring one"/><div className="orb-ring two"/><div className="orb-core"><Zap size={50} fill="currentColor"/></div><span className="float f1"><Bolt/> Efficient usage</span><span className="float f2"><Leaf/> Lower footprint</span></div><footer><span>● Smart energy dashboard</span><span>Designed for clarity, built for better habits</span></footer></section>
<div className="section-head"><div><h3>At a glance</h3><p>Key metrics from your energy activity</p></div><small>DEMO SNAPSHOT</small></div><section className="metrics"><Metric icon={<Zap/>} label="Today's usage" value={`${s.today_kwh.toFixed(1)} kWh`} note="Compared with yesterday" change={`${Math.abs(s.change_percent)}%`} down/><Metric icon={<Activity/>} label="This month" value={`${s.month_kwh.toFixed(1)} kWh`} note="Monthly consumption" change="MTD"/><Metric icon={<Gauge/>} label="Estimated cost" value={`LKR ${s.estimated_cost.toLocaleString()}`} note="Illustrative estimate" change="EST."/></section>
<section className="grid"><article className="panel"><div className="panel-head"><div><h3>Energy consumption</h3><p>Usage pattern across the selected period</p></div><button>Weekly <ChevronDown/></button></div><div className="chart-summary"><span>● Consumption <small>kWh</small></span><b>426.8 <small>kWh</small></b></div><div className="chart"><div className="axis"><span>40</span><span>30</span><span>20</span><span>10</span><span>0</span></div><div className="plot"><div className="lines"><i/><i/><i/><i/><i/></div><div className="bars">{trend.map((v,i)=><div className="bar-wrap" key={i}><div className="bar" style={{height:`${v}%`}}/><small>{['M','T','W','T','F','S','S','M','T','W','T','F'][i]}</small></div>)}</div></div></div><div className="chart-foot"><span><ArrowDownRight/> 8.2% less than previous period</span><small>Sample visualization · not meter data</small></div></article>
<article className="panel categories"><div className="panel-head"><div><h3>Usage by category</h3><p>Where energy goes</p></div><button>···</button></div><div className="donut-wrap"><div className="donut"><div><b>100%</b><small>sample mix</small></div></div></div><div className="legend"><Legend c="teal" label="Cooling & ventilation" v="34%"/><Legend c="blue" label="Kitchen appliances" v="26%"/><Legend c="violet" label="Lighting" v="18%"/><Legend c="gold" label="Other devices" v="22%"/></div></article></section>
<section className="insight"><div className="insight-icon"><CloudSun/></div><div><small>✦ LUMEN INSIGHT <em>DEMO</em></small><h3>Build your energy baseline first.</h3><p>Connect a meter or enter readings to turn sample charts into meaningful personal trends.</p></div><button>How to connect <ArrowUpRight/></button></section><div className="bottom"><span>© 2026 LUMEN Energy Intelligence</span><span>Clear data. Better energy decisions.</span></div></section></main></div>
}

function Metric({icon,label,value,note,change,down}:{icon:ReactNode;label:string;value:string;note:string;change:string;down?:boolean}) {
  return <article className="metric"><div className="metric-top"><span>{icon}</span><em className={down?'good':''}>{down?<ArrowDownRight/>:<ArrowUpRight/>}{change}</em></div><p>{label}</p><strong>{value}</strong><small>{note}</small></article>;
}

function Legend({c,label,v}:{c:string;label:string;v:string}) {
  return <div className="legend-row"><i className={c}/><span>{label}</span><b>{v}</b></div>;
}
