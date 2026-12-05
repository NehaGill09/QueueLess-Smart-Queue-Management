"use client";

import { useEffect, useMemo, useState } from "react";
import { Activity, ArrowUpRight, Bell, CalendarDays, Check, ChevronDown, Clock3, Command, Headphones, LayoutDashboard, Plus, QrCode, Search, Settings, Users, X } from "lucide-react";

type Ticket = { id: string; name: string; service: string; wait: number; status: "Waiting" | "Serving" | "Done" | "Skipped" | "Called" };
type ApiTicket = { id: string; number?: string; customer_name: string; service?: string; service_id: string; estimated_wait_minutes?: number; status: string };
const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const BRANCH = "branch-downtown";
const SERVICE_IDS: Record<string,string> = { "General consultation":"general", "Dental checkup":"dental", "Skin consultation":"skin" };
function mapTicket(t: ApiTicket): Ticket { const statuses: Record<string,Ticket["status"]> = {waiting:"Waiting",called:"Called",serving:"Serving",completed:"Done",skipped:"Skipped",cancelled:"Skipped"}; return {id:t.number || t.id,name:t.customer_name,service:t.service || t.service_id,wait:t.estimated_wait_minutes || 0,status:statuses[t.status] || "Waiting"}; }
const initial: Ticket[] = [
  { id: "A-024", name: "Olivia Rhye", service: "General consultation", wait: 8, status: "Serving" },
  { id: "A-025", name: "Phoenix Baker", service: "Dental checkup", wait: 16, status: "Waiting" },
  { id: "A-026", name: "Lana Steiner", service: "General consultation", wait: 24, status: "Waiting" },
  { id: "A-027", name: "Demi Wilkinson", service: "Skin consultation", wait: 32, status: "Waiting" },
  { id: "A-028", name: "Candice Wu", service: "Dental checkup", wait: 40, status: "Waiting" }
];
const nav = [{ label: "Overview", icon: LayoutDashboard }, { label: "Live queue", icon: Users }, { label: "Appointments", icon: CalendarDays }, { label: "Services", icon: Headphones }, { label: "Analytics", icon: Activity }];
export default function Home() {
  const [tickets, setTickets] = useState(initial);
  const [tab, setTab] = useState("Overview");
  const [query, setQuery] = useState("");
  const [showBooking, setShowBooking] = useState(false);
  const [customer, setCustomer] = useState("");
  const [service, setService] = useState("General consultation");
  const [notice, setNotice] = useState("Connecting to QueueLess API…");
  const [token, setToken] = useState("");
  const [showLogin, setShowLogin] = useState(false);
  const [email, setEmail] = useState("admin@queueless.local");
  const [password, setPassword] = useState("");
  useEffect(() => { setToken(sessionStorage.getItem("queueless_token") || ""); fetch(API + "/api/queues/" + BRANCH).then(r => r.ok ? r.json() : Promise.reject()).then(data => { setTickets(data.tickets.map(mapTicket)); setNotice("Connected to persistent live queue"); }).catch(() => setNotice("Demo mode — start the API to sync live queue data")); const ws = new WebSocket(API.replace(/^http/, "ws") + "/ws/queues/" + BRANCH); ws.onmessage = event => { const data = JSON.parse(event.data); setTickets(data.tickets.map(mapTicket)); setNotice("Live queue synchronized"); }; return () => ws.close(); }, []);
  const waiting = tickets.filter(t => t.status === "Waiting");
  const serving = tickets.find(t => t.status === "Serving");
  const filtered = useMemo(() => tickets.filter(t => (t.name + t.id + t.service).toLowerCase().includes(query.toLowerCase())), [tickets, query]);
  async function addTicket() {
    if (!customer.trim()) return;
    try { const response = await fetch(API + "/api/tickets", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({customer_name:customer.trim(),service_id:SERVICE_IDS[service],branch_id:BRANCH})}); if (!response.ok) throw new Error("API error"); const created = await response.json(); setTickets(v => [...v,mapTicket(created)]); setCustomer(""); setShowBooking(false); setNotice("Ticket saved to the live queue"); return; } catch { /* local demo fallback */ }
    const number = 24 + tickets.length + 1;
    setTickets(v => [...v, { id: `A-${String(number).padStart(3, "0")}`, name: customer.trim(), service, wait: waiting.length * 8 + 8, status: "Waiting" }]);
    setCustomer(""); setShowBooking(false); setNotice("New customer added to the queue");
  }
  async function nextCustomer() {
    if (!token) { setShowLogin(true); setNotice("Staff sign-in is required to manage the live queue"); return; }
    try { const data = await fetch(API + "/api/queues/" + BRANCH).then(r=>r.json()); const current = data.tickets.find((t:ApiTicket)=>t.status==="serving"); if(current) await fetch(API + "/api/tickets/" + current.id + "/transition",{method:"POST",headers:{"Content-Type":"application/json","Authorization":"Bearer "+token},body:JSON.stringify({action:"complete"})}); const fresh = await fetch(API + "/api/queues/" + BRANCH).then(r=>r.json()); const next = fresh.tickets.find((t:ApiTicket)=>t.status==="waiting"); if(next){ await fetch(API + "/api/tickets/" + next.id + "/transition",{method:"POST",headers:{"Content-Type":"application/json","Authorization":"Bearer "+token},body:JSON.stringify({action:"call"})}); await fetch(API + "/api/tickets/" + next.id + "/transition",{method:"POST",headers:{"Content-Type":"application/json","Authorization":"Bearer "+token},body:JSON.stringify({action:"start"})}); } setNotice("Live queue advanced"); return; } catch { setNotice("Queue update failed — check your staff session"); return; }
    setTickets(v => {
      const updated = v.map(t => t.status === "Serving" ? { ...t, status: "Done" as const } : t);
      const next = updated.findIndex(t => t.status === "Waiting");
      if (next >= 0) updated[next] = { ...updated[next], status: "Serving", wait: 0 };
      return updated.map((t, i) => t.status === "Waiting" ? { ...t, wait: Math.max(8, (i + 1) * 8) } : t);
    });
    setNotice("Queue advanced — next customer called");
  }
  async function skip(id: string) { if (!token) { setShowLogin(true); return; } try { const data = await fetch(API + "/api/queues/" + BRANCH).then(r=>r.json()); const target = data.tickets.find((t:ApiTicket)=>t.number===id); if(target) await fetch(API + "/api/tickets/" + target.id + "/transition",{method:"POST",headers:{"Content-Type":"application/json","Authorization":"Bearer "+token},body:JSON.stringify({action:"skip"})}); setNotice("Ticket skipped"); } catch { setNotice("Could not update ticket"); } }
  async function signIn() { const r = await fetch(API + "/api/auth/login",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email,password})}); if(!r.ok){setNotice("Sign-in failed — check credentials");return;} const data=await r.json(); sessionStorage.setItem("queueless_token",data.access_token);setToken(data.access_token);setPassword("");setShowLogin(false);setNotice("Staff administrator signed in"); }
  const done = tickets.filter(t => t.status === "Done").length;
  return <main className="app-shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark"><Command size={21}/></div><span>queue<span className="brand-light">less</span></span></div>
      <div className="workspace"><div className="workspace-icon">M</div><div><b>MedCare Clinic</b><small>Downtown branch</small></div><ChevronDown size={15}/></div>
      <p className="side-label">WORKSPACE</p>
      <nav>{nav.map(({label, icon: Icon}) => <button key={label} className={tab === label ? "nav-item active" : "nav-item"} onClick={() => setTab(label)}><Icon size={18}/>{label}{label === "Live queue" && <span className="nav-count">{waiting.length}</span>}</button>)}</nav>
      <div className="sidebar-bottom"><button className="nav-item" onClick={() => setNotice("Settings are available in the full account edition")}><Settings size={18}/>Settings</button><div className="help-card"><div className="help-icon"><Headphones size={18}/></div><b>Need a hand?</b><p>Our team is here to help you get started.</p><button onClick={() => setNotice("Support request noted in this demo")}>Get support <ArrowUpRight size={14}/></button></div><div className="profile"><div className="avatar">JD</div><div><b>Jordan Davis</b><small>Clinic administrator</small></div><ChevronDown size={15}/></div></div>
    </aside>
    <section className="main-area">
      <header className="topbar"><div className="crumb">Workspace <span>/</span> <b>{tab}</b></div><div className="top-actions"><span className="live-indicator"><i/> Live updates</span><button className="icon-btn" aria-label="Notifications" onClick={() => setNotice("You're all caught up")}><Bell size={18}/></button>{token ? <button className="soft-btn" onClick={() => { sessionStorage.removeItem("queueless_token"); setToken(""); setNotice("Signed out"); }}>Sign out</button> : <button className="soft-btn" onClick={() => setShowLogin(true)}>Staff sign in</button>}<div className="avatar small">JD</div></div></header>
      <div className="content">
        <div className="welcome-row"><div><div className="eyebrow">SATURDAY, DECEMBER 5, 2026</div><h1>{tab === "Overview" ? "Good morning, Jordan" : tab}</h1><p>Here&apos;s what&apos;s happening at your clinic today.</p></div><button className="primary-btn" onClick={() => setShowBooking(true)}><Plus size={17}/> Add to queue</button></div>
        <div className="notice"><span><i/> {notice}</span><button onClick={() => setNotice("Live queue is running smoothly")}><X size={14}/></button></div>
        <div className="metrics">
          <Metric title="People in queue" value={String(waiting.length + (serving ? 1 : 0))} note="Across all services" icon={<Users/>} trend="+12%" />
          <Metric title="Avg. wait time" value={waiting.length ? `${Math.round(waiting.reduce((a,t)=>a+t.wait,0)/waiting.length)} min` : "0 min"} note="Estimated right now" icon={<Clock3/>} trend="-8%" />
          <Metric title="Served today" value={String(done + 18)} note="Customers completed" icon={<Check/>} trend="+18%" />
          <Metric title="Appointments" value="32" note="8 remaining today" icon={<CalendarDays/>} trend="+4%" />
        </div>
        <div className="section-heading"><div><h2>Queue overview</h2><p>Manage today&apos;s customer flow</p></div><button className="text-btn" onClick={() => setTab("Live queue")}>View full queue <ArrowUpRight size={15}/></button></div>
        <div className="dashboard-grid">
          <div className="panel queue-panel"><div className="panel-head"><div><h3>Current queue</h3><p>Updated just now <span className="dot"/></p></div><button className="soft-btn" onClick={() => setShowBooking(true)}><Plus size={15}/> Add customer</button></div>
            <div className="queue-summary"><div><span className="queue-big">{String(waiting.length + (serving ? 1 : 0)).padStart(2,"0")}</span><span className="queue-caption">customers in line</span></div><div className="queue-divider"/><div><span className="queue-big">{waiting.length ? waiting[0].wait : 0}<small> min</small></span><span className="queue-caption">next estimated wait</span></div><div className="queue-divider"/><div><span className="queue-big">08<small> min</small></span><span className="queue-caption">avg. service time</span></div></div>
            <div className="table-tools"><div className="search-box"><Search size={15}/><input placeholder="Search customers..." value={query} onChange={e=>setQuery(e.target.value)}/></div><button className="filter-btn">Today <ChevronDown size={14}/></button></div>
            <div className="ticket-list"><div className="ticket-header"><span>TICKET / CUSTOMER</span><span>SERVICE</span><span>WAIT TIME</span><span>STATUS</span><span/></div>{filtered.map(t=><div className="ticket-row" key={t.id}><div className="ticket-person"><span className="ticket-id">{t.id}</span><b>{t.name}</b></div><span className="service-name">{t.service}</span><span className="wait-time">{t.status==="Serving" ? "Now serving" : t.status==="Waiting" ? `~${t.wait} min` : "—"}</span><span className={`status ${t.status.toLowerCase()}`}>{t.status}</span><button className="more-btn" onClick={()=>skip(t.id)} aria-label={`Skip ${t.name}`}>···</button></div>)}</div>
            <div className="panel-foot"><span>Showing {filtered.length} of {tickets.length} customers</span><button onClick={()=>setTab("Live queue")}>Open queue <ArrowUpRight size={14}/></button></div>
          </div>
          <div className="right-column">
            <div className="panel serving-panel"><div className="panel-head"><div><h3>Now serving</h3><p>Consultation room 02</p></div><span className="serving-pulse"><i/> LIVE</span></div><div className="serving-ticket"><span className="ticket-id">{serving?.id ?? "—"}</span><h2>{serving?.name ?? "No active ticket"}</h2><p>{serving?.service ?? "Call the next customer to begin"}</p></div><button className="next-btn" onClick={nextCustomer}>Complete & call next <ArrowUpRight size={16}/></button></div>
            <div className="panel service-panel"><div className="panel-head"><div><h3>Popular services</h3><p>Today&apos;s demand</p></div><button className="more-btn">···</button></div><Service name="General consultation" count={18} percent={78} color="purple"/><Service name="Dental checkup" count={12} percent={56} color="blue"/><Service name="Skin consultation" count={8} percent={34} color="orange"/><button className="service-link" onClick={()=>setTab("Services")}>Manage services <ArrowUpRight size={14}/></button></div>
            <div className="tip-card"><div className="tip-top"><span>QUEUELESS TIP</span><QrCode size={19}/></div><h3>Make check-ins effortless</h3><p>Let customers scan your branch QR code to join the queue instantly.</p><button onClick={()=>setNotice("Branch QR code preview is coming soon")}>Explore QR check-in <ArrowUpRight size={14}/></button></div>
          </div>
        </div>
        <footer>© 2026 QueueLess <span>•</span> Built for better customer experiences <span className="footer-right">Privacy · Help center · Status</span></footer>
      </div>
    </section>
    {showLogin && <div className="modal-backdrop" onClick={()=>setShowLogin(false)}><div className="modal" onClick={e=>e.stopPropagation()}><div className="modal-head"><div><span className="eyebrow">STAFF ACCESS</span><h2>Sign in</h2></div><button className="icon-btn" onClick={()=>setShowLogin(false)}><X/></button></div><label>Email<input type="email" value={email} onChange={e=>setEmail(e.target.value)}/></label><label>Password<input type="password" value={password} onChange={e=>setPassword(e.target.value)}/></label><button className="primary-btn modal-submit" onClick={signIn} disabled={!email || !password}>Sign in securely <ArrowUpRight size={16}/></button><p className="modal-hint">Use the administrator credentials configured in backend environment variables.</p></div></div>}
    {showBooking && <div className="modal-backdrop" onClick={()=>setShowBooking(false)}><div className="modal" onClick={e=>e.stopPropagation()}><div className="modal-head"><div><span className="eyebrow">NEW WALK-IN</span><h2>Add to queue</h2></div><button className="icon-btn" onClick={()=>setShowBooking(false)}><X/></button></div><label>Customer name<input autoFocus placeholder="e.g. Alex Morgan" value={customer} onChange={e=>setCustomer(e.target.value)}/></label><label>Service<select value={service} onChange={e=>setService(e.target.value)}><option>General consultation</option><option>Dental checkup</option><option>Skin consultation</option></select></label><button className="primary-btn modal-submit" onClick={addTicket} disabled={!customer.trim()}>Create queue ticket <ArrowUpRight size={16}/></button></div></div>}
  </main>;
}
function Metric({title,value,note,icon,trend}:{title:string;value:string;note:string;icon:React.ReactNode;trend:string}) { return <div className="metric-card"><div className="metric-top"><span>{title}</span><span className="metric-icon">{icon}</span></div><div className="metric-value">{value}</div><div className="metric-bottom"><span>{note}</span><b>{trend}</b></div></div>; }
function Service({name,count,percent,color}:{name:string;count:number;percent:number;color:string}) { return <div className="service-item"><div className="service-line"><span>{name}</span><b>{count}</b></div><div className="progress"><i className={color} style={{width:`${percent}%`}}/></div></div>; }
