import React, { useEffect, useState } from 'react';
import { useReactFlow } from '@xyflow/react';
import { getLayoutedElements } from '../utils/layout';
import { ENTITY_DEFINITIONS } from '../types/entities';
import { Shield, Search, Filter, Globe, Server, Scan, Loader2 } from 'lucide-react';

interface SystemStatus {
  error?: boolean;
  osint_platforms?: number;
  osint_ok?: boolean;
  bio_label?: string;
  bio_ok?: boolean;
  dossier_count?: number;
  storage_ok?: boolean;
}

const Sidebar = () => {
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const { setNodes, setEdges, getNodes, getEdges } = useReactFlow();
  const [searchQuery, setSearchQuery] = useState('');
  const [showContext, setShowContext] = useState(false);
  const [contextOccupation, setContextOccupation] = useState('');
  const [contextLocation, setContextLocation] = useState('');
  const [isSearching, setIsSearching] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);

  const handleSearch = async (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && searchQuery.trim() && !isSearching) {
      setIsSearching(true);
      setSearchError(null);
      try {
        const res = await fetch('http://localhost:5000/api/graph/search', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ 
            query: searchQuery.trim(),
            context: {
              occupation: contextOccupation.trim() || undefined,
              location: contextLocation.trim() || undefined
            }
          })
        });
        
        if (!res.ok) {
          throw new Error(`Server responded with ${res.status}`);
        }

        const data = await res.json();
        if (data.nodes && data.edges) {
          const newFlowNodes = data.nodes.map((n: { id: string; type: string; label: string; metadata: Record<string, unknown> }) => ({
            id: n.id,
            type: 'osintNode',
            position: { x: 0, y: 0 },
            data: {
              type: n.type,
              label: n.label,
              status: 'ready',
              properties: {},
              metadata: n.metadata
            }
          }));
          
          const newFlowEdges = data.edges.map((e: { source: string; target: string; label: string }) => ({
            id: `edge_${e.source}_${e.target}`,
            source: e.source,
            target: e.target,
            label: e.label,
            animated: true
          }));

          const allNodes = [...getNodes(), ...newFlowNodes];
          const allEdges = [...getEdges(), ...newFlowEdges];
          
          const { nodes: layoutedNodes, edges: layoutedEdges } = getLayoutedElements(allNodes, allEdges);
          setNodes(layoutedNodes);
          setEdges(layoutedEdges);
        } else {
          setSearchError('No intelligence found for target.');
        }
      } catch (err) {
        console.error('Search failed:', err);
        setSearchError('Engine offline or target unresolvable.');
      } finally {
        setIsSearching(false);
        setSearchQuery('');
      }
    }
  };

  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const res = await fetch('http://localhost:5000/api/status');
        const data = await res.json();
        setStatus(data);
      } catch (err) {
        console.error('Failed to fetch status:', err);
        setStatus({ error: true });
      }
    };
    fetchStatus();
    const interval = setInterval(fetchStatus, 30000);
    return () => clearInterval(interval);
  }, []);

  const onDragStart = (event: React.DragEvent, nodeType: string) => {
    event.dataTransfer.setData('application/reactflow', nodeType);
    event.dataTransfer.effectAllowed = 'move';
  };

  return (
    <aside className="flex h-screen w-72 flex-col glass border-r border-border">
      <div className="p-6 border-b border-border">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-accent/20">
            <Shield className="h-6 w-6 text-accent" />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight text-white">IDEXIS</h1>
            <p className="text-[10px] uppercase tracking-[0.2em] text-accent font-semibold">Graph Engine</p>
          </div>
        </div>
        
        <div className="relative mt-6">
          {isSearching ? (
            <Loader2 className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-accent animate-spin" />
          ) : (
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          )}
          <input 
            type="text" 
            placeholder={isSearching ? "Running OSINT Scan..." : "Global Search (Press Enter)..."} 
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onKeyDown={handleSearch}
            disabled={isSearching}
            className={`w-full rounded-md bg-white/5 py-2 pl-10 pr-4 text-sm outline-none ring-1 transition-all text-white ${
              searchError ? 'ring-red-500/50 focus:ring-red-500/80' : 'ring-white/10 focus:ring-accent/50'
            }`}
          />
          {searchError && (
            <p className="mt-2 text-[10px] text-red-400 font-bold uppercase tracking-wider pl-1">{searchError}</p>
          )}
          <div className="mt-3 flex items-center gap-2">
            <button 
              onClick={() => setShowContext(!showContext)}
              className="text-[10px] text-accent/80 hover:text-accent font-semibold uppercase tracking-wider transition-colors"
            >
              {showContext ? '- Hide Context' : '+ Add Target Context'}
            </button>
          </div>
          {showContext && (
            <div className="mt-2 flex flex-col gap-2 p-3 bg-black/20 rounded-lg border border-white/5">
              <input 
                type="text" 
                placeholder="Known Occupation (e.g. Lecturer)" 
                value={contextOccupation}
                onChange={(e) => setContextOccupation(e.target.value)}
                className="w-full rounded bg-white/5 py-1.5 px-3 text-xs outline-none text-white ring-1 ring-white/10 focus:ring-accent/50 transition-all"
              />
              <input 
                type="text" 
                placeholder="Known Location (e.g. London)" 
                value={contextLocation}
                onChange={(e) => setContextLocation(e.target.value)}
                className="w-full rounded bg-white/5 py-1.5 px-3 text-xs outline-none text-white ring-1 ring-white/10 focus:ring-accent/50 transition-all"
              />
            </div>
          )}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-4 custom-scrollbar">
        <div className="mb-4 flex items-center justify-between px-2">
          <span className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground">Entity Palette</span>
          <Filter className="h-3 w-3 text-muted-foreground cursor-pointer hover:text-accent" />
        </div>
        
        <div className="grid grid-cols-2 gap-3">
          {Object.values(ENTITY_DEFINITIONS).map((entity) => {
            const Icon = entity.icon;
            return (
              <div
                key={entity.type}
                className="group flex flex-col items-center justify-center rounded-xl bg-white/5 p-4 transition-all hover:bg-white/10 hover:shadow-lg hover:shadow-accent/5 cursor-grab active:cursor-grabbing border border-white/5 hover:border-accent/20"
                onDragStart={(event) => onDragStart(event, entity.type)}
                draggable
              >
                <div 
                  className="mb-2 flex h-10 w-10 items-center justify-center rounded-lg transition-transform group-hover:scale-110"
                  style={{ backgroundColor: `${entity.color}20` }}
                >
                  <Icon className="h-5 w-5" style={{ color: entity.color }} />
                </div>
                <span className="text-[11px] font-medium text-foreground/70 group-hover:text-foreground">
                  {entity.label}
                </span>
              </div>
            );
          })}
        </div>
      </div>

      <div className="p-4 border-t border-border">
        <div className="rounded-lg bg-accent/10 p-3">
          <p className="text-[10px] text-accent font-medium uppercase leading-tight mb-2">System Telemetry</p>
          
          {!status ? (
            <div className="flex items-center gap-2">
              <div className="h-2 w-2 rounded-full bg-yellow-500 animate-pulse" />
              <span className="text-[11px] text-foreground/60">Probing Engines...</span>
            </div>
          ) : status.error ? (
            <div className="flex items-center gap-2">
              <div className="h-2 w-2 rounded-full bg-red-500" />
              <span className="text-[11px] text-red-400">Core Offline</span>
            </div>
          ) : (
            <div className="flex flex-col gap-2">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Globe className="h-3 w-3 text-emerald-400" />
                  <span className="text-[10px] text-foreground/70">OSINT</span>
                </div>
                <div className="flex items-center gap-1">
                  <span className="text-[9px] text-emerald-500">{status.osint_platforms || 0} modules</span>
                  <div className={`h-1.5 w-1.5 rounded-full ${status.osint_ok ? 'bg-emerald-500' : 'bg-red-500'}`} />
                </div>
              </div>
              
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Scan className="h-3 w-3 text-blue-400" />
                  <span className="text-[10px] text-foreground/70">Biometrics</span>
                </div>
                <div className="flex items-center gap-1">
                  <span className="text-[9px] text-blue-500 truncate max-w-[60px]">{status.bio_label || 'UNAVAILABLE'}</span>
                  <div className={`h-1.5 w-1.5 rounded-full ${status.bio_ok ? 'bg-emerald-500' : 'bg-red-500'}`} />
                </div>
              </div>

              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Server className="h-3 w-3 text-purple-400" />
                  <span className="text-[10px] text-foreground/70">Dossiers</span>
                </div>
                <div className="flex items-center gap-1">
                  <span className="text-[9px] text-purple-500">{status.dossier_count || 0} local</span>
                  <div className={`h-1.5 w-1.5 rounded-full ${status.storage_ok ? 'bg-emerald-500' : 'bg-red-500'}`} />
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </aside>
  );
};

export default Sidebar;
