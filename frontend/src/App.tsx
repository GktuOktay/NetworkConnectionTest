import { useState, useEffect, Fragment } from 'react';
import {
  Wifi,
  AlertTriangle,
  Database,
  RefreshCw,
  FileText,
  Activity,
  ChevronDown,
  ChevronUp,
  Play,
  Pause,
} from 'lucide-react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  AreaChart,
  Area,
} from 'recharts';
import { useI18n } from './i18n';

const BACKEND_URL =
  import.meta.env.VITE_BACKEND_URL !== undefined && import.meta.env.VITE_BACKEND_URL !== ''
    ? import.meta.env.VITE_BACKEND_URL
    : import.meta.env.DEV
      ? 'http://localhost:8000'
      : '';

interface SystemStatus {
  collector_connected: boolean;
  last_heartbeat: string | null;
  db_connected: boolean;
  total_ping_records: number;
  total_disconnects: number;
  db_size_mb: number;
  version: string;
  current_network: string | null;
  measuring?: boolean;
  pause_reason?: string | null;
}

interface DisconnectEvent {
  id: number;
  started_at: string;
  ended_at: string | null;
  duration_seconds: number | null;
  traceroute_snapshot: string | null;
  network_name: string | null;
}

interface Speedtest {
  id: number;
  timestamp: string;
  download_mbps: number;
  upload_mbps: number;
  ping_ms: number;
  server_name: string | null;
  network_name: string | null;
}

interface AggregatedMetric {
  timestamp: string;
  target: string;
  avg_latency_ms: number;
  max_latency_ms: number;
  avg_jitter_ms: number;
  packet_loss_pct: number;
}

export default function App() {
  const { lang, setLang, t, locale } = useI18n();
  const [activeTab, setActiveTab] = useState<'dashboard' | 'disconnects' | 'speedtests' | 'settings'>('dashboard');
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [disconnects, setDisconnects] = useState<DisconnectEvent[]>([]);
  const [speedtests, setSpeedtests] = useState<Speedtest[]>([]);
  const [chartData, setChartData] = useState<AggregatedMetric[]>([]);
  const [chartPeriod, setChartPeriod] = useState<'minutely' | 'hourly' | 'daily' | 'weekly'>('minutely');
  const [speedtestPeriod, setSpeedtestPeriod] = useState<'minutely' | 'hourly' | 'daily' | 'weekly'>('minutely');
  const [speedtestChartData, setSpeedtestChartData] = useState<Speedtest[]>([]);
  const [timelineDate, setTimelineDate] = useState<string>(new Date().toISOString().split('T')[0]);
  const [timelineData, setTimelineData] = useState<{ hour: string; count: number }[]>([]);
  const [hoveredHour, setHoveredHour] = useState<string | null>(null);
  const [expandedDisconnect, setExpandedDisconnect] = useState<number | null>(null);

  const [committedSpeed, setCommittedSpeed] = useState<number>(100);
  const [pingTargets, setPingTargets] = useState<string[]>([]);
  const [pingInterval, setPingInterval] = useState<number>(3.0);
  const [speedtestInterval, setSpeedtestInterval] = useState<number>(1800);
  const [disconnectThreshold, setDisconnectThreshold] = useState<number>(3);
  const [collectorActive, setCollectorActive] = useState<boolean>(false);
  const [networkFilterMode, setNetworkFilterMode] = useState<'all' | 'allowlist' | 'denylist'>('all');
  const [networkFilterList, setNetworkFilterList] = useState<string[]>([]);
  const [newNetworkRule, setNewNetworkRule] = useState('');
  const [newTarget, setNewTarget] = useState('');
  const [showStartupPrompt, setShowStartupPrompt] = useState(false);
  const [startupBusy, setStartupBusy] = useState(false);

  const SESSION_PROMPT_KEY = 'netconnection.startup_prompt_done';

  const setCollectorActiveRemote = async (nextVal: boolean) => {
    const res = await fetch(`${BACKEND_URL}/api/system/config`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ COLLECTOR_ACTIVE: nextVal }),
    });
    if (!res.ok) {
      throw new Error('Failed to update collector status');
    }
    setCollectorActive(nextVal);
  };

  const fetchStatus = async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/system/status`);
      const data = await res.json();
      setStatus(data);
    } catch (err) {
      console.error('Error fetching system status:', err);
    }
  };

  const fetchDisconnects = async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/disconnects`);
      const data = await res.json();
      setDisconnects(data);
    } catch (err) {
      console.error('Error fetching disconnects:', err);
    }
  };

  const fetchSpeedtests = async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/speedtests`);
      const data = await res.json();
      setSpeedtests(data);
    } catch (err) {
      console.error('Error fetching speedtests:', err);
    }
  };

  const fetchChartData = async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/metrics/aggregate?period=${chartPeriod}`);
      const data = await res.json();
      setChartData([...data].reverse());
    } catch (err) {
      console.error('Error fetching chart data:', err);
    }
  };

  const fetchSpeedtestChartData = async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/speedtests/aggregate?period=${speedtestPeriod}`);
      const data = await res.json();
      setSpeedtestChartData([...data].reverse());
    } catch (err) {
      console.error('Error fetching speedtest chart data:', err);
    }
  };

  const fetchTimelineData = async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/system/timeline?date=${timelineDate}`);
      const data = await res.json();
      setTimelineData(data);
    } catch (err) {
      console.error('Error fetching timeline data:', err);
    }
  };

  const navigateTimelineDate = (days: number) => {
    const current = new Date(timelineDate);
    current.setDate(current.getDate() + days);
    setTimelineDate(current.toISOString().split('T')[0]);
  };

  const fetchSettings = async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/system/config`);
      const data = await res.json();
      setCommittedSpeed(data.COMMITTED_SPEED);
      setPingTargets(data.PING_TARGETS);
      setPingInterval(data.PING_INTERVAL);
      setSpeedtestInterval(data.SPEEDTEST_INTERVAL);
      setDisconnectThreshold(data.DISCONNECT_THRESHOLD);
      setCollectorActive(data.COLLECTOR_ACTIVE);
      setNetworkFilterMode(data.NETWORK_FILTER_MODE || 'all');
      setNetworkFilterList(data.NETWORK_FILTER_LIST || []);
    } catch (err) {
      console.error('Error fetching settings:', err);
    }
  };

  const saveSettings = async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/system/config`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          COMMITTED_SPEED: committedSpeed,
          PING_TARGETS: pingTargets,
          PING_INTERVAL: pingInterval,
          SPEEDTEST_INTERVAL: speedtestInterval,
          DISCONNECT_THRESHOLD: disconnectThreshold,
          COLLECTOR_ACTIVE: collectorActive,
          NETWORK_FILTER_MODE: networkFilterMode,
          NETWORK_FILTER_LIST: networkFilterList,
        }),
      });
      if (res.ok) {
        alert(t('configSaved'));
      }
    } catch (err) {
      console.error('Error saving settings:', err);
    }
  };

  const toggleCollectorActive = async () => {
    const nextVal = !collectorActive;
    try {
      await setCollectorActiveRemote(nextVal);
    } catch (err) {
      console.error('Error toggling collector status:', err);
    }
  };

  const finishStartupPrompt = async (start: boolean) => {
    setStartupBusy(true);
    try {
      await setCollectorActiveRemote(start);
      try {
        sessionStorage.setItem(SESSION_PROMPT_KEY, start ? 'started' : 'skipped');
      } catch {
        /* ignore */
      }
      setShowStartupPrompt(false);
      await fetchStatus();
    } catch (err) {
      console.error('Error applying startup choice:', err);
    } finally {
      setStartupBusy(false);
    }
  };

  const handleAddTarget = () => {
    if (newTarget && !pingTargets.includes(newTarget)) {
      setPingTargets([...pingTargets, newTarget]);
      setNewTarget('');
    }
  };

  const handleRemoveTarget = (targetToRemove: string) => {
    setPingTargets(pingTargets.filter((x) => x !== targetToRemove));
  };

  const handleAddNetworkRule = () => {
    const value = newNetworkRule.trim();
    if (value && !networkFilterList.includes(value)) {
      setNetworkFilterList([...networkFilterList, value]);
      setNewNetworkRule('');
    }
  };

  const handleAddCurrentNetworkRule = () => {
    const value = status?.current_network?.trim();
    if (value && !networkFilterList.includes(value)) {
      setNetworkFilterList([...networkFilterList, value]);
    }
  };

  const handleRemoveNetworkRule = (rule: string) => {
    setNetworkFilterList(networkFilterList.filter((r) => r !== rule));
  };

  useEffect(() => {
    fetchStatus();
    fetchSettings();
    const interval = setInterval(fetchStatus, 5000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    let cancelled = false;
    const run = async () => {
      let alreadyDone = false;
      try {
        alreadyDone = Boolean(sessionStorage.getItem(SESSION_PROMPT_KEY));
      } catch {
        alreadyDone = false;
      }
      if (alreadyDone || cancelled) return;

      // Pause measuring until the user confirms the network.
      try {
        await setCollectorActiveRemote(false);
      } catch {
        /* backend may be down briefly */
      }
      if (!cancelled) {
        setShowStartupPrompt(true);
        fetchStatus();
      }
    };
    run();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (activeTab === 'dashboard') {
      fetchChartData();
      fetchTimelineData();
    } else if (activeTab === 'disconnects') {
      fetchDisconnects();
    } else if (activeTab === 'speedtests') {
      fetchSpeedtests();
      fetchSpeedtestChartData();
    }
  }, [activeTab, chartPeriod, speedtestPeriod, timelineDate]);

  const formatTime = (isoString: string) => new Date(isoString).toLocaleString(locale);

  const formatXAxis = (val: string) => {
    const d = new Date(val);
    if (chartPeriod === 'minutely' || chartPeriod === 'hourly') {
      return d.toLocaleTimeString(locale, { hour: '2-digit', minute: '2-digit' });
    }
    return d.toLocaleDateString(locale, { day: '2-digit', month: 'short' });
  };

  const formatSpeedtestXAxis = (val: string) => {
    const d = new Date(val);
    if (speedtestPeriod === 'minutely' || speedtestPeriod === 'hourly') {
      return d.toLocaleTimeString(locale, { hour: '2-digit', minute: '2-digit' });
    }
    return d.toLocaleDateString(locale, { day: '2-digit', month: 'short' });
  };

  const downloadPdfReport = () => {
    window.open(`${BACKEND_URL}/api/report/generate?lang=${lang}`, '_blank');
  };

  const downloadExcelExport = () => {
    window.open(`${BACKEND_URL}/api/report/excel?lang=${lang}`, '_blank');
  };

  const periodButtons = (
    period: typeof chartPeriod,
    setPeriod: (p: typeof chartPeriod) => void,
    compact?: boolean
  ) => {
    const style = compact
      ? { padding: '4px 10px', fontSize: '12px' as const }
      : { padding: '6px 14px', fontSize: '13px' as const };
    const items: { key: typeof chartPeriod; label: 'periodMinutely' | 'periodHourly' | 'periodDaily' | 'periodWeekly' }[] = [
      { key: 'minutely', label: 'periodMinutely' },
      { key: 'hourly', label: 'periodHourly' },
      { key: 'daily', label: 'periodDaily' },
      { key: 'weekly', label: 'periodWeekly' },
    ];
    return items.map(({ key, label }) => (
      <button
        key={key}
        className={`btn btn-secondary ${period === key ? 'active' : ''}`}
        onClick={() => setPeriod(key)}
        style={style}
      >
        {t(label)}
      </button>
    ));
  };

  return (
    <div>
      {showStartupPrompt && (
        <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="startup-title">
          <div className="modal-card glass-panel">
            <h2 id="startup-title" style={{ fontSize: '18px', fontWeight: 700, marginBottom: '10px' }}>
              {t('startupTitle')}
            </h2>
            <p style={{ fontSize: '14px', color: 'var(--text-secondary)', marginBottom: '16px', lineHeight: 1.5 }}>
              {t('startupBody')}
            </p>
            <div
              style={{
                padding: '12px 14px',
                borderRadius: '10px',
                background: 'rgba(59, 130, 246, 0.1)',
                border: '1px solid rgba(59, 130, 246, 0.25)',
                marginBottom: '18px',
              }}
            >
              <div style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '4px' }}>
                {t('startupNetwork')}
              </div>
              <div style={{ fontSize: '15px', fontWeight: 600 }}>
                {status?.current_network || t('startupWaitingNetwork')}
              </div>
            </div>
            <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
              <button
                className="btn btn-success"
                disabled={startupBusy}
                onClick={() => finishStartupPrompt(true)}
                style={{ flex: 1, justifyContent: 'center', minWidth: '160px' }}
              >
                {t('startupStart')}
              </button>
              <button
                className="btn btn-secondary"
                disabled={startupBusy}
                onClick={() => finishStartupPrompt(false)}
                style={{ flex: 1, justifyContent: 'center', minWidth: '160px' }}
              >
                {t('startupSkip')}
              </button>
            </div>
            <p style={{ fontSize: '11px', color: 'var(--text-secondary)', marginTop: '14px', lineHeight: 1.4 }}>
              {t('startupNote')}
            </p>
          </div>
        </div>
      )}

      <header>
        <div className="logo-section">
          <div className="logo-icon">
            <Wifi size={20} color="white" />
          </div>
          <div>
            <div className="logo-text">NetConnection</div>
            <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>{t('appSubtitle')}</div>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
          <div
            className="status-pill"
            style={{ gap: '6px', padding: '4px 8px' }}
            role="group"
            aria-label="Language"
          >
            <button
              type="button"
              className="btn btn-secondary"
              style={{
                padding: '2px 8px',
                fontSize: '12px',
                fontWeight: lang === 'tr' ? 700 : 400,
                opacity: lang === 'tr' ? 1 : 0.6,
              }}
              onClick={() => setLang('tr')}
            >
              TR
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              style={{
                padding: '2px 8px',
                fontSize: '12px',
                fontWeight: lang === 'en' ? 700 : 400,
                opacity: lang === 'en' ? 1 : 0.6,
              }}
              onClick={() => setLang('en')}
            >
              EN
            </button>
          </div>
          {status && (
            <>
              {status.current_network && (
                <div
                  className="status-pill"
                  style={{
                    background: 'rgba(59, 130, 246, 0.1)',
                    color: 'var(--accent-color)',
                    borderColor: 'rgba(59, 130, 246, 0.2)',
                  }}
                >
                  <span>
                    {t('networkLabel')}: {status.current_network}
                  </span>
                </div>
              )}
              <div className="status-pill">
                <span className={`pulse-dot ${status.collector_connected ? 'online' : 'offline'}`} />
                <span>
                  {t('collectorLabel')}:{' '}
                  {!status.collector_connected
                    ? t('collectorOffline')
                    : status.measuring === false
                      ? t('measuringPaused')
                      : t('collectorOnline')}
                </span>
              </div>
              {status.collector_connected && status.measuring === false && status.pause_reason && (
                <div className="status-pill" style={{ color: 'var(--warning)' }}>
                  <span>
                    {status.pause_reason === 'network_filter'
                      ? t('pauseNetworkFilter')
                      : t('pauseStopped')}
                  </span>
                </div>
              )}
              <div className="status-pill" style={{ color: 'var(--text-secondary)' }}>
                <span>
                  {t('recordsLabel', {
                    count: status.total_ping_records.toLocaleString(locale),
                  })}
                </span>
              </div>
            </>
          )}
          <button
            className={`btn ${collectorActive ? 'btn-danger' : 'btn-success'}`}
            style={{ padding: '6px 12px', fontSize: '13px', display: 'inline-flex', alignItems: 'center', gap: '6px' }}
            onClick={toggleCollectorActive}
          >
            {collectorActive ? <Pause size={14} /> : <Play size={14} />}
            {collectorActive ? t('stop') : t('start')}
          </button>
          <button className="btn btn-secondary" style={{ padding: '6px 12px' }} onClick={fetchStatus}>
            <RefreshCw size={14} />
          </button>
        </div>
      </header>

      <main className="container">
        <div className="tabs-nav">
          <button
            className={`tab-btn ${activeTab === 'dashboard' ? 'active' : ''}`}
            onClick={() => setActiveTab('dashboard')}
          >
            {t('tabDashboard')}
          </button>
          <button
            className={`tab-btn ${activeTab === 'disconnects' ? 'active' : ''}`}
            onClick={() => setActiveTab('disconnects')}
          >
            {t('tabDisconnects', { count: status?.total_disconnects ?? 0 })}
          </button>
          <button
            className={`tab-btn ${activeTab === 'speedtests' ? 'active' : ''}`}
            onClick={() => setActiveTab('speedtests')}
          >
            {t('tabSpeedtests')}
          </button>
          <button
            className={`tab-btn ${activeTab === 'settings' ? 'active' : ''}`}
            onClick={() => setActiveTab('settings')}
          >
            {t('tabSettings')}
          </button>
        </div>

        {activeTab === 'dashboard' && (
          <div>
            <div className="grid-stats">
              <div className="glass-panel">
                <div
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    color: 'var(--text-secondary)',
                    fontSize: '13px',
                    marginBottom: '8px',
                  }}
                >
                  <span>{t('avgLatency')}</span>
                  <Activity size={16} />
                </div>
                <div style={{ fontSize: '28px', fontWeight: 'bold' }}>
                  {chartData.length > 0
                    ? (
                        chartData.reduce((acc, curr) => acc + (curr.avg_latency_ms || 0), 0) /
                        chartData.length
                      ).toFixed(2)
                    : '-'}{' '}
                  ms
                </div>
              </div>

              <div className="glass-panel">
                <div
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    color: 'var(--text-secondary)',
                    fontSize: '13px',
                    marginBottom: '8px',
                  }}
                >
                  <span>{t('disconnectCount')}</span>
                  <AlertTriangle size={16} color="var(--danger)" />
                </div>
                <div style={{ fontSize: '28px', fontWeight: 'bold', color: 'var(--danger)' }}>
                  {status?.total_disconnects ?? 0}
                </div>
              </div>

              <div className="glass-panel">
                <div
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    color: 'var(--text-secondary)',
                    fontSize: '13px',
                    marginBottom: '8px',
                  }}
                >
                  <span>{t('dbSize')}</span>
                  <Database size={16} />
                </div>
                <div style={{ fontSize: '28px', fontWeight: 'bold' }}>{status?.db_size_mb ?? 0} MB</div>
              </div>

              <div
                className="glass-panel"
                style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: '10px', padding: '16px' }}
              >
                <button
                  className="btn"
                  onClick={downloadPdfReport}
                  style={{ width: '100%', justifyContent: 'center', padding: '12px' }}
                >
                  <FileText size={18} />
                  {t('generatePdf')}
                </button>
                <button
                  className="btn btn-secondary"
                  onClick={downloadExcelExport}
                  style={{ width: '100%', justifyContent: 'center', padding: '12px' }}
                >
                  <Database size={18} />
                  {t('generateExcel')}
                </button>
                <p style={{ fontSize: '11px', color: 'var(--text-secondary)', margin: 0, textAlign: 'center' }}>
                  {t('exportHint')}
                </p>
              </div>
            </div>

            <div className="glass-panel" style={{ marginBottom: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '15px' }}>
                <div>
                  <h3 style={{ fontSize: '15px', fontWeight: 'bold' }}>{t('timelineTitle')}</h3>
                  <p
                    style={{
                      fontSize: '11px',
                      color: hoveredHour ? 'var(--success)' : 'var(--text-secondary)',
                      transition: 'all 0.2s ease',
                      fontWeight: hoveredHour ? 'bold' : 'normal',
                    }}
                  >
                    {hoveredHour ? hoveredHour : t('timelineHint')}
                  </p>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <button
                    className="btn btn-secondary"
                    style={{ padding: '6px 12px', fontSize: '12px' }}
                    onClick={() => navigateTimelineDate(-1)}
                  >
                    {t('prevDay')}
                  </button>
                  <span style={{ fontSize: '14px', fontWeight: '600', minWidth: '100px', textAlign: 'center' }}>
                    {timelineDate === new Date().toISOString().split('T')[0] ? t('today') : timelineDate}
                  </span>
                  <button
                    className="btn btn-secondary"
                    style={{ padding: '6px 12px', fontSize: '12px' }}
                    onClick={() => navigateTimelineDate(1)}
                    disabled={timelineDate === new Date().toISOString().split('T')[0]}
                  >
                    {t('nextDay')}
                  </button>
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(24, 1fr)', gap: '4px', margin: '15px 0 10px 0' }}>
                {timelineData.map((hourObj, idx) => {
                  let color = 'rgba(255,255,255,0.05)';
                  let statusText = t('noData');
                  if (hourObj.count > 60) {
                    color = 'var(--success)';
                    statusText = t('activeHigh');
                  } else if (hourObj.count > 0) {
                    color = 'rgba(16, 185, 129, 0.4)';
                    statusText = t('activeLow');
                  }

                  return (
                    <div
                      key={idx}
                      style={{
                        height: '35px',
                        background: color,
                        borderRadius: '4px',
                        cursor: 'pointer',
                        position: 'relative',
                        transition: 'transform 0.15s ease',
                      }}
                      title={t('hourTitle', { hour: hourObj.hour, status: statusText, count: hourObj.count })}
                      onMouseEnter={(e) => {
                        e.currentTarget.style.transform = 'scale(1.1)';
                        setHoveredHour(
                          t('hourStatus', { hour: hourObj.hour, status: statusText, count: hourObj.count })
                        );
                      }}
                      onMouseLeave={(e) => {
                        e.currentTarget.style.transform = 'scale(1.0)';
                        setHoveredHour(null);
                      }}
                    />
                  );
                })}
              </div>

              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', color: 'var(--text-secondary)' }}>
                <span>00:00</span>
                <span>06:00</span>
                <span>12:00</span>
                <span>18:00</span>
                <span>23:00</span>
              </div>
            </div>

            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                marginBottom: '20px',
                background: 'rgba(255,255,255,0.02)',
                padding: '12px 20px',
                borderRadius: '12px',
                border: '1px solid var(--border-color)',
              }}
            >
              <span style={{ fontSize: '14px', fontWeight: '500', color: 'var(--text-secondary)' }}>
                {t('chartPeriod')}
              </span>
              <div style={{ display: 'flex', gap: '8px' }}>{periodButtons(chartPeriod, setChartPeriod)}</div>
            </div>

            <div className="glass-panel" style={{ marginBottom: '30px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                <div>
                  <h3 style={{ fontSize: '16px', fontWeight: 'bold' }}>{t('latencyChartTitle')}</h3>
                  <p style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>{t('latencyChartSubtitle')}</p>
                </div>
              </div>

              <div style={{ width: '100%', height: 350 }}>
                {chartData.length === 0 ? (
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      height: '100%',
                      color: 'var(--text-secondary)',
                    }}
                  >
                    {t('loadingData')}
                  </div>
                ) : (
                  <ResponsiveContainer>
                    <LineChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                      <XAxis
                        dataKey="timestamp"
                        tickFormatter={formatXAxis}
                        stroke="var(--text-secondary)"
                        fontSize={11}
                      />
                      <YAxis stroke="var(--text-secondary)" fontSize={11} />
                      <Tooltip
                        contentStyle={{
                          background: '#1e293b',
                          border: '1px solid rgba(255,255,255,0.1)',
                          borderRadius: '8px',
                        }}
                        labelFormatter={(val) => formatTime(val as string)}
                      />
                      <Line
                        type="monotone"
                        dataKey="avg_latency_ms"
                        name={t('seriesAvgPing')}
                        stroke="var(--accent-color)"
                        strokeWidth={2}
                        dot={false}
                      />
                      <Line
                        type="monotone"
                        dataKey="max_latency_ms"
                        name={t('seriesMaxPing')}
                        stroke="var(--warning)"
                        strokeWidth={1}
                        dot={false}
                        strokeDasharray="4 4"
                      />
                      <Line
                        type="monotone"
                        dataKey="avg_jitter_ms"
                        name={t('seriesJitter')}
                        stroke="var(--success)"
                        strokeWidth={2}
                        dot={false}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>

            <div className="glass-panel">
              <h3 style={{ fontSize: '16px', fontWeight: 'bold', marginBottom: '20px' }}>{t('packetLossTitle')}</h3>
              <div style={{ width: '100%', height: 200 }}>
                {chartData.length === 0 ? (
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      height: '100%',
                      color: 'var(--text-secondary)',
                    }}
                  >
                    {t('loadingData')}
                  </div>
                ) : (
                  <ResponsiveContainer>
                    <AreaChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                      <XAxis
                        dataKey="timestamp"
                        tickFormatter={formatXAxis}
                        stroke="var(--text-secondary)"
                        fontSize={11}
                      />
                      <YAxis stroke="var(--text-secondary)" fontSize={11} />
                      <Tooltip
                        contentStyle={{
                          background: '#1e293b',
                          border: '1px solid rgba(255,255,255,0.1)',
                          borderRadius: '8px',
                        }}
                        labelFormatter={(val) => formatTime(val as string)}
                      />
                      <Area
                        type="monotone"
                        dataKey="packet_loss_pct"
                        name={t('seriesPacketLoss')}
                        stroke="var(--danger)"
                        fill="var(--danger-glow)"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'disconnects' && (
          <div className="glass-panel">
            <h3 style={{ fontSize: '16px', fontWeight: 'bold', marginBottom: '20px' }}>{t('disconnectLogsTitle')}</h3>

            {disconnects.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)' }}>
                {t('noDisconnects')}
              </div>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th>{t('colStatus')}</th>
                    <th>{t('colNetwork')}</th>
                    <th>{t('colStarted')}</th>
                    <th>{t('colEnded')}</th>
                    <th>{t('colDuration')}</th>
                    <th>{t('colDetails')}</th>
                  </tr>
                </thead>
                <tbody>
                  {disconnects.map((d) => (
                    <Fragment key={d.id}>
                      <tr>
                        <td>
                          {d.ended_at ? (
                            <span className="badge badge-success">{t('statusResolved')}</span>
                          ) : (
                            <span className="badge badge-danger">{t('statusActive')}</span>
                          )}
                        </td>
                        <td style={{ fontWeight: '500' }}>{d.network_name ?? t('unknown')}</td>
                        <td>{formatTime(d.started_at)}</td>
                        <td>{d.ended_at ? formatTime(d.ended_at) : t('inProgress')}</td>
                        <td>{d.duration_seconds ?? '-'}</td>
                        <td>
                          <button
                            className="btn btn-secondary"
                            style={{ padding: '4px 8px', fontSize: '12px' }}
                            onClick={() => setExpandedDisconnect(expandedDisconnect === d.id ? null : d.id)}
                          >
                            {expandedDisconnect === d.id ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                            {t('traceroute')}
                          </button>
                        </td>
                      </tr>
                      {expandedDisconnect === d.id && (
                        <tr>
                          <td colSpan={6}>
                            <div style={{ padding: '10px 0' }}>
                              <strong>{t('tracerouteTitle')}</strong>
                              <pre className="traceroute-code">
                                {d.traceroute_snapshot || t('tracerouteMissing')}
                              </pre>
                            </div>
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        )}

        {activeTab === 'speedtests' && (
          <div>
            <div className="glass-panel" style={{ marginBottom: '30px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                <div>
                  <h3 style={{ fontSize: '16px', fontWeight: 'bold' }}>{t('speedPerfTitle')}</h3>
                  <p style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>{t('speedPerfSubtitle')}</p>
                </div>
                <div style={{ display: 'flex', gap: '8px' }}>
                  {periodButtons(speedtestPeriod, setSpeedtestPeriod, true)}
                </div>
              </div>
              <div style={{ width: '100%', height: 350 }}>
                {speedtestChartData.length === 0 ? (
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      height: '100%',
                      color: 'var(--text-secondary)',
                    }}
                  >
                    {t('noSpeedData')}
                  </div>
                ) : (
                  <ResponsiveContainer>
                    <LineChart data={speedtestChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                      <XAxis
                        dataKey="timestamp"
                        tickFormatter={formatSpeedtestXAxis}
                        stroke="var(--text-secondary)"
                        fontSize={11}
                      />
                      <YAxis stroke="var(--text-secondary)" fontSize={11} />
                      <Tooltip
                        contentStyle={{
                          background: '#1e293b',
                          border: '1px solid rgba(255,255,255,0.1)',
                          borderRadius: '8px',
                        }}
                        labelFormatter={(val) => formatTime(val as string)}
                      />
                      <Line
                        type="monotone"
                        dataKey="download_mbps"
                        name={t('seriesDownload')}
                        stroke="var(--success)"
                        strokeWidth={2}
                      />
                      <Line
                        type="monotone"
                        dataKey="upload_mbps"
                        name={t('seriesUpload')}
                        stroke="var(--accent-color)"
                        strokeWidth={2}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>

            <div className="glass-panel">
              <h3 style={{ fontSize: '16px', fontWeight: 'bold', marginBottom: '20px' }}>{t('speedHistoryTitle')}</h3>
              <table>
                <thead>
                  <tr>
                    <th>{t('colTime')}</th>
                    <th>{t('colNetwork')}</th>
                    <th>{t('colServer')}</th>
                    <th>{t('colDownload')}</th>
                    <th>{t('colUpload')}</th>
                    <th>{t('colSpeedPing')}</th>
                  </tr>
                </thead>
                <tbody>
                  {speedtests.map((s) => (
                    <tr key={s.id}>
                      <td>{formatTime(s.timestamp)}</td>
                      <td style={{ fontWeight: '500' }}>{s.network_name ?? t('unknown')}</td>
                      <td>{s.server_name || t('unknownServer')}</td>
                      <td style={{ color: 'var(--success)', fontWeight: 'bold' }}>{s.download_mbps.toFixed(2)}</td>
                      <td style={{ color: 'var(--accent-color)', fontWeight: 'bold' }}>{s.upload_mbps.toFixed(2)}</td>
                      <td>{s.ping_ms.toFixed(1)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {activeTab === 'settings' && (
          <div className="glass-panel" style={{ maxWidth: '600px', margin: '0 auto' }}>
            <h3 style={{ fontSize: '16px', fontWeight: 'bold', marginBottom: '20px' }}>{t('settingsTitle')}</h3>

            <div className="form-group">
              <label>{t('committedSpeed')}</label>
              <input
                type="number"
                className="form-control"
                value={committedSpeed}
                onChange={(e) => setCommittedSpeed(Number(e.target.value))}
              />
            </div>

            <div className="form-group">
              <label>{t('pingInterval')}</label>
              <input
                type="number"
                className="form-control"
                value={pingInterval}
                onChange={(e) => setPingInterval(Number(e.target.value))}
              />
            </div>

            <div className="form-group">
              <label>{t('speedtestInterval')}</label>
              <input
                type="number"
                className="form-control"
                value={speedtestInterval}
                onChange={(e) => setSpeedtestInterval(Number(e.target.value))}
              />
            </div>

            <div className="form-group">
              <label>{t('disconnectThreshold')}</label>
              <input
                type="number"
                className="form-control"
                value={disconnectThreshold}
                onChange={(e) => setDisconnectThreshold(Number(e.target.value))}
              />
            </div>

            <div className="form-group">
              <label>{t('pingTargets')}</label>
              <div style={{ display: 'flex', gap: '10px', marginBottom: '10px' }}>
                <input
                  type="text"
                  className="form-control"
                  placeholder={t('targetPlaceholder')}
                  value={newTarget}
                  onChange={(e) => setNewTarget(e.target.value)}
                />
                <button className="btn" onClick={handleAddTarget}>
                  {t('add')}
                </button>
              </div>

              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                {pingTargets.map((target) => (
                  <span
                    key={target}
                    className="badge badge-success"
                    style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}
                  >
                    {target}
                    <span
                      style={{ cursor: 'pointer', fontWeight: 'bold', marginLeft: '4px' }}
                      onClick={() => handleRemoveTarget(target)}
                    >
                      ×
                    </span>
                  </span>
                ))}
              </div>
            </div>

            <div className="form-group" style={{ marginTop: '28px' }}>
              <h4 style={{ fontSize: '15px', fontWeight: 'bold', marginBottom: '8px' }}>
                {t('networkRulesTitle')}
              </h4>
              <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '12px' }}>
                {t('networkRulesHint')}
              </p>
              <div style={{ fontSize: '13px', marginBottom: '12px' }}>
                <strong>{t('currentNetworkLabel')}:</strong>{' '}
                {status?.current_network || t('unknown')}
              </div>
              <label>{t('filterModeLabel')}</label>
              <select
                className="form-control"
                value={networkFilterMode}
                onChange={(e) =>
                  setNetworkFilterMode(e.target.value as 'all' | 'allowlist' | 'denylist')
                }
                style={{ marginBottom: '12px' }}
              >
                <option value="all">{t('filterModeAll')}</option>
                <option value="allowlist">{t('filterModeAllow')}</option>
                <option value="denylist">{t('filterModeDeny')}</option>
              </select>

              {networkFilterMode !== 'all' && (
                <>
                  <label>{t('filterListLabel')}</label>
                  <div style={{ display: 'flex', gap: '10px', marginBottom: '10px', flexWrap: 'wrap' }}>
                    <input
                      type="text"
                      className="form-control"
                      placeholder={t('filterListPlaceholder')}
                      value={newNetworkRule}
                      onChange={(e) => setNewNetworkRule(e.target.value)}
                      style={{ flex: 1, minWidth: '180px' }}
                    />
                    <button className="btn" type="button" onClick={handleAddNetworkRule}>
                      {t('add')}
                    </button>
                    <button className="btn btn-secondary" type="button" onClick={handleAddCurrentNetworkRule}>
                      {t('addCurrentNetwork')}
                    </button>
                  </div>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                    {networkFilterList.map((rule) => (
                      <span
                        key={rule}
                        className="badge badge-success"
                        style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}
                      >
                        {rule}
                        <span
                          style={{ cursor: 'pointer', fontWeight: 'bold', marginLeft: '4px' }}
                          onClick={() => handleRemoveNetworkRule(rule)}
                          title={t('remove')}
                        >
                          ×
                        </span>
                      </span>
                    ))}
                  </div>
                </>
              )}
            </div>

            <button
              className="btn"
              style={{ marginTop: '20px', width: '100%', justifyContent: 'center' }}
              onClick={saveSettings}
            >
              {t('saveSettings')}
            </button>
          </div>
        )}
      </main>
    </div>
  );
}
