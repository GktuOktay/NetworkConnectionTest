import { useState, useEffect } from 'react';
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
  Pause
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
  Area 
} from 'recharts';

const BACKEND_URL = 'http://localhost:8000';

interface SystemStatus {
  collector_connected: boolean;
  last_heartbeat: string | null;
  db_connected: boolean;
  total_ping_records: number;
  total_disconnects: number;
  db_size_mb: number;
  version: string;
  current_network: string | null;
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
  
  // Settings State
  const [committedSpeed, setCommittedSpeed] = useState<number>(100);
  const [pingTargets, setPingTargets] = useState<string[]>([]);
  const [pingInterval, setPingInterval] = useState<number>(3.0);
  const [speedtestInterval, setSpeedtestInterval] = useState<number>(1800);
  const [disconnectThreshold, setDisconnectThreshold] = useState<number>(3);
  const [collectorActive, setCollectorActive] = useState<boolean>(true);
  const [newTarget, setNewTarget] = useState('');
  
  // Fetch System Status
  const fetchStatus = async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/system/status`);
      const data = await res.json();
      setStatus(data);
    } catch (err) {
      console.error("Error fetching system status:", err);
    }
  };

  // Fetch Disconnect Events
  const fetchDisconnects = async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/disconnects`);
      const data = await res.json();
      setDisconnects(data);
    } catch (err) {
      console.error("Error fetching disconnects:", err);
    }
  };

  // Fetch Speedtests
  const fetchSpeedtests = async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/speedtests`);
      const data = await res.json();
      setSpeedtests(data);
    } catch (err) {
      console.error("Error fetching speedtests:", err);
    }
  };

  // Fetch Aggregated Chart Data
  const fetchChartData = async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/metrics/aggregate?period=${chartPeriod}`);
      const data = await res.json();
      // Reverse to show oldest first in chronological chart
      setChartData([...data].reverse());
    } catch (err) {
      console.error("Error fetching chart data:", err);
    }
  };

  const fetchSpeedtestChartData = async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/speedtests/aggregate?period=${speedtestPeriod}`);
      const data = await res.json();
      setSpeedtestChartData([...data].reverse());
    } catch (err) {
      console.error("Error fetching speedtest chart data:", err);
    }
  };

  const fetchTimelineData = async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/system/timeline?date=${timelineDate}`);
      const data = await res.json();
      setTimelineData(data);
    } catch (err) {
      console.error("Error fetching timeline data:", err);
    }
  };

  const navigateTimelineDate = (days: number) => {
    const current = new Date(timelineDate);
    current.setDate(current.getDate() + days);
    setTimelineDate(current.toISOString().split('T')[0]);
  };

  // Fetch Settings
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
    } catch (err) {
      console.error("Error fetching settings:", err);
    }
  };

  // Save Settings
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
          COLLECTOR_ACTIVE: collectorActive
        })
      });
      if (res.ok) {
        alert("Configuration saved successfully!");
      }
    } catch (err) {
      console.error("Error saving settings:", err);
    }
  };

  const toggleCollectorActive = async () => {
    const nextVal = !collectorActive;
    try {
      const res = await fetch(`${BACKEND_URL}/api/system/config`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          COLLECTOR_ACTIVE: nextVal
        })
      });
      if (res.ok) {
        setCollectorActive(nextVal);
      }
    } catch (err) {
      console.error("Error toggling collector status:", err);
    }
  };

  const handleAddTarget = () => {
    if (newTarget && !pingTargets.includes(newTarget)) {
      setPingTargets([...pingTargets, newTarget]);
      setNewTarget('');
    }
  };

  const handleRemoveTarget = (targetToRemove: string) => {
    setPingTargets(pingTargets.filter(t => t !== targetToRemove));
  };

  useEffect(() => {
    fetchStatus();
    fetchSettings();
    const interval = setInterval(fetchStatus, 5000);
    return () => clearInterval(interval);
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

  // Format Time Helpers
  const formatTime = (isoString: string) => {
    return new Date(isoString).toLocaleString('tr-TR');
  };

  const formatXAxis = (val: string) => {
    const d = new Date(val);
    if (chartPeriod === 'minutely' || chartPeriod === 'hourly') {
      return d.toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' });
    }
    return d.toLocaleDateString('tr-TR', { day: '2-digit', month: 'short' });
  };

  const formatSpeedtestXAxis = (val: string) => {
    const d = new Date(val);
    if (speedtestPeriod === 'minutely' || speedtestPeriod === 'hourly') {
      return d.toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' });
    }
    return d.toLocaleDateString('tr-TR', { day: '2-digit', month: 'short' });
  };

  const downloadPdfReport = () => {
    window.open(`${BACKEND_URL}/api/report/generate`, '_blank');
  };

  return (
    <div>
      <header>
        <div className="logo-section">
          <div className="logo-icon">
            <Wifi size={20} color="white" />
          </div>
          <div>
            <div className="logo-text">NetConnection</div>
            <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Internet Monitoring Panel</div>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
          {status && (
            <>
              {status.current_network && (
                <div className="status-pill" style={{ background: 'rgba(59, 130, 246, 0.1)', color: 'var(--accent-color)', borderColor: 'rgba(59, 130, 246, 0.2)' }}>
                  <span>Ağ: {status.current_network}</span>
                </div>
              )}
              <div className="status-pill">
                <span className={`pulse-dot ${status.collector_connected ? 'online' : 'offline'}`} />
                <span>Collector: {status.collector_connected ? 'Online' : 'Offline'}</span>
              </div>
              <div className="status-pill" style={{ color: 'var(--text-secondary)' }}>
                <span>Veriler: {status.total_ping_records.toLocaleString()} kayıt</span>
              </div>
            </>
          )}
          <button 
            className={`btn ${collectorActive ? 'btn-danger' : 'btn-success'}`} 
            style={{ padding: '6px 12px', fontSize: '13px', display: 'inline-flex', alignItems: 'center', gap: '6px' }}
            onClick={toggleCollectorActive}
          >
            {collectorActive ? <Pause size={14} /> : <Play size={14} />}
            {collectorActive ? 'Durdur' : 'Başlat'}
          </button>
          <button className="btn btn-secondary" style={{ padding: '6px 12px' }} onClick={fetchStatus}>
            <RefreshCw size={14} />
          </button>
        </div>
      </header>

      <main className="container">
        {/* Navigation Tabs */}
        <div className="tabs-nav">
          <button 
            className={`tab-btn ${activeTab === 'dashboard' ? 'active' : ''}`}
            onClick={() => setActiveTab('dashboard')}
          >
            Dashboard
          </button>
          <button 
            className={`tab-btn ${activeTab === 'disconnects' ? 'active' : ''}`}
            onClick={() => setActiveTab('disconnects')}
          >
            Kopma Olayları ({status?.total_disconnects ?? 0})
          </button>
          <button 
            className={`tab-btn ${activeTab === 'speedtests' ? 'active' : ''}`}
            onClick={() => setActiveTab('speedtests')}
          >
            Hız Testleri
          </button>
          <button 
            className={`tab-btn ${activeTab === 'settings' ? 'active' : ''}`}
            onClick={() => setActiveTab('settings')}
          >
            Sistem Ayarları
          </button>
        </div>

        {/* TAB CONTENTS */}

        {activeTab === 'dashboard' && (
          <div>
            {/* Quick Metrics Stats Grid */}
            <div className="grid-stats">
              <div className="glass-panel">
                <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--text-secondary)', fontSize: '13px', marginBottom: '8px' }}>
                  <span>Ortalama Gecikme</span>
                  <Activity size={16} />
                </div>
                <div style={{ fontSize: '28px', fontWeight: 'bold' }}>
                  {chartData.length > 0 ? (chartData.reduce((acc, curr) => acc + (curr.avg_latency_ms || 0), 0) / chartData.length).toFixed(2) : '-'} ms
                </div>
              </div>

              <div className="glass-panel">
                <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--text-secondary)', fontSize: '13px', marginBottom: '8px' }}>
                  <span>Kopma Sayısı</span>
                  <AlertTriangle size={16} color="var(--danger)" />
                </div>
                <div style={{ fontSize: '28px', fontWeight: 'bold', color: 'var(--danger)' }}>
                  {status?.total_disconnects ?? 0}
                </div>
              </div>

              <div className="glass-panel">
                <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--text-secondary)', fontSize: '13px', marginBottom: '8px' }}>
                  <span>Veritabanı Boyutu</span>
                  <Database size={16} />
                </div>
                <div style={{ fontSize: '28px', fontWeight: 'bold' }}>
                  {status?.db_size_mb ?? 0} MB
                </div>
              </div>

              <div className="glass-panel" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <button className="btn" onClick={downloadPdfReport} style={{ width: '100%', height: '100%', justifyContent: 'center', padding: '16px' }}>
                  <FileText size={18} />
                  Kanıt Raporu Oluştur (PDF)
                </button>
              </div>
            </div>

            {/* Daily Data Collection Timeline */}
            <div className="glass-panel" style={{ marginBottom: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '15px' }}>
                <div>
                  <h3 style={{ fontSize: '15px', fontWeight: 'bold' }}>Günlük Veri Toplama Çizelgesi</h3>
                  <p style={{ fontSize: '11px', color: hoveredHour ? 'var(--success)' : 'var(--text-secondary)', transition: 'all 0.2s ease', fontWeight: hoveredHour ? 'bold' : 'normal' }}>
                    {hoveredHour ? hoveredHour : 'Hangi saatlerde veri toplandığını (aktiflik durumunu) izleyin'}
                  </p>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <button className="btn btn-secondary" style={{ padding: '6px 12px', fontSize: '12px' }} onClick={() => navigateTimelineDate(-1)}>
                    &larr; Önceki Gün
                  </button>
                  <span style={{ fontSize: '14px', fontWeight: '600', minWidth: '100px', textAlign: 'center' }}>
                    {timelineDate === new Date().toISOString().split('T')[0] ? 'Bugün' : timelineDate}
                  </span>
                  <button 
                    className="btn btn-secondary" 
                    style={{ padding: '6px 12px', fontSize: '12px' }} 
                    onClick={() => navigateTimelineDate(1)}
                    disabled={timelineDate === new Date().toISOString().split('T')[0]}
                  >
                    Sonraki Gün &rarr;
                  </button>
                </div>
              </div>

              {/* 24-Hour Activity Grid */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(24, 1fr)', gap: '4px', margin: '15px 0 10px 0' }}>
                {timelineData.map((hourObj, idx) => {
                  let color = 'rgba(255,255,255,0.05)';
                  let statusText = 'Veri Yok';
                  if (hourObj.count > 60) {
                    color = 'var(--success)';
                    statusText = 'Aktif (Yüksek)';
                  } else if (hourObj.count > 0) {
                    color = 'rgba(16, 185, 129, 0.4)';
                    statusText = 'Aktif (Düşük)';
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
                        transition: 'transform 0.15s ease'
                      }}
                      title={`${hourObj.hour} - ${statusText} (${hourObj.count} kayıt)`}
                      onMouseEnter={(e) => {
                        e.currentTarget.style.transform = 'scale(1.1)';
                        setHoveredHour(`Saat ${hourObj.hour}: ${statusText} (${hourObj.count} kayıt)`);
                      }}
                      onMouseLeave={(e) => {
                        e.currentTarget.style.transform = 'scale(1.0)';
                        setHoveredHour(null);
                      }}
                    />
                  );
                })}
              </div>

              {/* Timeline labels */}
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', color: 'var(--text-secondary)' }}>
                <span>00:00</span>
                <span>06:00</span>
                <span>12:00</span>
                <span>18:00</span>
                <span>23:00</span>
              </div>
            </div>

            {/* Global Period Selector */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px', background: 'rgba(255,255,255,0.02)', padding: '12px 20px', borderRadius: '12px', border: '1px solid var(--border-color)' }}>
              <span style={{ fontSize: '14px', fontWeight: '500', color: 'var(--text-secondary)' }}>Grafik Zaman Aralığı:</span>
              <div style={{ display: 'flex', gap: '8px' }}>
                <button 
                  className={`btn btn-secondary ${chartPeriod === 'minutely' ? 'active' : ''}`}
                  onClick={() => setChartPeriod('minutely')}
                  style={{ padding: '6px 14px', fontSize: '13px' }}
                >
                  Dakikalık
                </button>
                <button 
                  className={`btn btn-secondary ${chartPeriod === 'hourly' ? 'active' : ''}`}
                  onClick={() => setChartPeriod('hourly')}
                  style={{ padding: '6px 14px', fontSize: '13px' }}
                >
                  Saatlik
                </button>
                <button 
                  className={`btn btn-secondary ${chartPeriod === 'daily' ? 'active' : ''}`}
                  onClick={() => setChartPeriod('daily')}
                  style={{ padding: '6px 14px', fontSize: '13px' }}
                >
                  Günlük
                </button>
                <button 
                  className={`btn btn-secondary ${chartPeriod === 'weekly' ? 'active' : ''}`}
                  onClick={() => setChartPeriod('weekly')}
                  style={{ padding: '6px 14px', fontSize: '13px' }}
                >
                  Haftalık
                </button>
              </div>
            </div>

            {/* Latency and Jitter Chart */}
            <div className="glass-panel" style={{ marginBottom: '30px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                <div>
                  <h3 style={{ fontSize: '16px', fontWeight: 'bold' }}>Gecikme (Ping) ve Jitter Analizi</h3>
                  <p style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Zaman aralığına göre ortalama gecikme ve jitter değerleri</p>
                </div>
              </div>
              
              <div style={{ width: '100%', height: 350 }}>
                {chartData.length === 0 ? (
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--text-secondary)' }}>
                    Veri yükleniyor...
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
                        contentStyle={{ background: '#1e293b', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px' }}
                        labelFormatter={(val) => formatTime(val as string)}
                      />
                      <Line type="monotone" dataKey="avg_latency_ms" name="Ortalama Ping (ms)" stroke="var(--accent-color)" strokeWidth={2} dot={false} />
                      <Line type="monotone" dataKey="max_latency_ms" name="Maksimum Ping (ms)" stroke="var(--warning)" strokeWidth={1} dot={false} strokeDasharray="4 4" />
                      <Line type="monotone" dataKey="avg_jitter_ms" name="Jitter (ms)" stroke="var(--success)" strokeWidth={2} dot={false} />
                    </LineChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>

            {/* Packet Loss Chart */}
            <div className="glass-panel">
              <h3 style={{ fontSize: '16px', fontWeight: 'bold', marginBottom: '20px' }}>Paket Kaybı Oranı (%)</h3>
              <div style={{ width: '100%', height: 200 }}>
                {chartData.length === 0 ? (
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--text-secondary)' }}>
                    Veri yükleniyor...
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
                        contentStyle={{ background: '#1e293b', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px' }}
                        labelFormatter={(val) => formatTime(val as string)}
                      />
                      <Area type="monotone" dataKey="packet_loss_pct" name="Paket Kaybı (%)" stroke="var(--danger)" fill="var(--danger-glow)" />
                    </AreaChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'disconnects' && (
          <div className="glass-panel">
            <h3 style={{ fontSize: '16px', fontWeight: 'bold', marginBottom: '20px' }}>Bağlantı Kesinti Logları</h3>
            
            {disconnects.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)' }}>
                Harika! Herhangi bir kopma olayı kaydedilmemiş.
              </div>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th>Durum</th>
                    <th>Ağ (Network)</th>
                    <th>Başlangıç Zamanı</th>
                    <th>Bitiş Zamanı</th>
                    <th>Süre (sn)</th>
                    <th>Detaylar</th>
                  </tr>
                </thead>
                <tbody>
                  {disconnects.map((d) => (
                    <>
                      <tr key={d.id}>
                        <td>
                          {d.ended_at ? (
                            <span className="badge badge-success">Giderildi</span>
                          ) : (
                            <span className="badge badge-danger">Aktif Kopma</span>
                          )}
                        </td>
                        <td style={{ fontWeight: '500' }}>{d.network_name ?? 'Bilinmeyen'}</td>
                        <td>{formatTime(d.started_at)}</td>
                        <td>{d.ended_at ? formatTime(d.ended_at) : 'Devam ediyor'}</td>
                        <td>{d.duration_seconds ?? '-'}</td>
                        <td>
                          <button 
                            className="btn btn-secondary" 
                            style={{ padding: '4px 8px', fontSize: '12px' }}
                            onClick={() => setExpandedDisconnect(expandedDisconnect === d.id ? null : d.id)}
                          >
                            {expandedDisconnect === d.id ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                            Traceroute
                          </button>
                        </td>
                      </tr>
                      {expandedDisconnect === d.id && (
                        <tr>
                          <td colSpan={5}>
                            <div style={{ padding: '10px 0' }}>
                              <strong>Kopma Anındaki Traceroute Snaphot:</strong>
                              <pre className="traceroute-code">
                                {d.traceroute_snapshot || "Traceroute snapshot bulunamadı."}
                              </pre>
                            </div>
                          </td>
                        </tr>
                      )}
                    </>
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
                  <h3 style={{ fontSize: '16px', fontWeight: 'bold' }}>Hız Testi Performansı</h3>
                  <p style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Farklı zaman aralıklarına göre ortalama hız değerleri</p>
                </div>
                <div style={{ display: 'flex', gap: '8px' }}>
                  <button 
                    className={`btn btn-secondary ${speedtestPeriod === 'minutely' ? 'active' : ''}`}
                    onClick={() => setSpeedtestPeriod('minutely')}
                    style={{ padding: '4px 10px', fontSize: '12px' }}
                  >
                    Dakikalık
                  </button>
                  <button 
                    className={`btn btn-secondary ${speedtestPeriod === 'hourly' ? 'active' : ''}`}
                    onClick={() => setSpeedtestPeriod('hourly')}
                    style={{ padding: '4px 10px', fontSize: '12px' }}
                  >
                    Saatlik
                  </button>
                  <button 
                    className={`btn btn-secondary ${speedtestPeriod === 'daily' ? 'active' : ''}`}
                    onClick={() => setSpeedtestPeriod('daily')}
                    style={{ padding: '4px 10px', fontSize: '12px' }}
                  >
                    Günlük
                  </button>
                  <button 
                    className={`btn btn-secondary ${speedtestPeriod === 'weekly' ? 'active' : ''}`}
                    onClick={() => setSpeedtestPeriod('weekly')}
                    style={{ padding: '4px 10px', fontSize: '12px' }}
                  >
                    Haftalık
                  </button>
                </div>
              </div>
              <div style={{ width: '100%', height: 350 }}>
                {speedtestChartData.length === 0 ? (
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--text-secondary)' }}>
                    Hız testi verisi bulunmamaktadır.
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
                        contentStyle={{ background: '#1e293b', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px' }}
                        labelFormatter={(val) => formatTime(val as string)}
                      />
                      <Line type="monotone" dataKey="download_mbps" name="İndirme (Mbps)" stroke="var(--success)" strokeWidth={2} />
                      <Line type="monotone" dataKey="upload_mbps" name="Yükleme (Mbps)" stroke="var(--accent-color)" strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>

            <div className="glass-panel">
              <h3 style={{ fontSize: '16px', fontWeight: 'bold', marginBottom: '20px' }}>Geçmiş Hız Testleri</h3>
              <table>
                <thead>
                  <tr>
                    <th>Zaman</th>
                    <th>Ağ (Network)</th>
                    <th>Sunucu</th>
                    <th>İndirme (Mbps)</th>
                    <th>Yükleme (Mbps)</th>
                    <th>Hız Testi Ping (ms)</th>
                  </tr>
                </thead>
                <tbody>
                  {speedtests.map((s) => (
                    <tr key={s.id}>
                      <td>{formatTime(s.timestamp)}</td>
                      <td style={{ fontWeight: '500' }}>{s.network_name ?? 'Bilinmeyen'}</td>
                      <td>{s.server_name || 'Bilinmeyen Sunucu'}</td>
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
            <h3 style={{ fontSize: '16px', fontWeight: 'bold', marginBottom: '20px' }}>Sistem Yapılandırması</h3>
            
            <div className="form-group">
              <label>Taahhüt Edilen İndirme Hızı (Mbps)</label>
              <input 
                type="number" 
                className="form-control" 
                value={committedSpeed}
                onChange={(e) => setCommittedSpeed(Number(e.target.value))}
              />
            </div>

            <div className="form-group">
              <label>Ping Ölçüm Aralığı (Saniye)</label>
              <input 
                type="number" 
                className="form-control" 
                value={pingInterval}
                onChange={(e) => setPingInterval(Number(e.target.value))}
              />
            </div>

            <div className="form-group">
              <label>Hız Testi Ölçüm Aralığı (Saniye - örn: 1800 saniye = 30 dakika)</label>
              <input 
                type="number" 
                className="form-control" 
                value={speedtestInterval}
                onChange={(e) => setSpeedtestInterval(Number(e.target.value))}
              />
            </div>

            <div className="form-group">
              <label>Kopma Tespit Eşiği (Arka Arkaya Başarısız Ping Sayısı)</label>
              <input 
                type="number" 
                className="form-control" 
                value={disconnectThreshold}
                onChange={(e) => setDisconnectThreshold(Number(e.target.value))}
              />
            </div>

            <div className="form-group">
              <label>Ping Hedefleri (Sunucular/IP'ler)</label>
              <div style={{ display: 'flex', gap: '10px', marginBottom: '10px' }}>
                <input 
                  type="text" 
                  className="form-control" 
                  placeholder="örn: 8.8.8.8 veya google.com"
                  value={newTarget}
                  onChange={(e) => setNewTarget(e.target.value)}
                />
                <button className="btn" onClick={handleAddTarget}>Ekle</button>
              </div>
              
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                {pingTargets.map((t) => (
                  <span key={t} className="badge badge-success" style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
                    {t}
                    <span 
                      style={{ cursor: 'pointer', fontWeight: 'bold', marginLeft: '4px' }} 
                      onClick={() => handleRemoveTarget(t)}
                    >
                      ×
                    </span>
                  </span>
                ))}
              </div>
            </div>

            <button className="btn" style={{ marginTop: '20px', width: '100%', justifyContent: 'center' }} onClick={saveSettings}>
              Ayarları Kaydet
            </button>
          </div>
        )}
      </main>
    </div>
  );
}
