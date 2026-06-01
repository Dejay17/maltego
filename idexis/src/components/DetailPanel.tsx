import React, { useState, useEffect } from 'react';
import { type Node, useReactFlow } from '@xyflow/react';
import { ENTITY_DEFINITIONS, type EntityType } from '../types/entities';
import { Info, Settings, History, ChevronRight, ExternalLink } from 'lucide-react';

interface DetailPanelProps {
  selectedNode: Node | null;
}

const DetailPanel = ({ selectedNode }: DetailPanelProps) => {
  const { setNodes } = useReactFlow();
  const [properties, setProperties] = useState<Record<string, string>>({});
  const [isSaved, setIsSaved] = useState(false);

  useEffect(() => {
    if (selectedNode) {
      const type = selectedNode.data.type as EntityType;
      const def = ENTITY_DEFINITIONS[type];
      const existingProps = (selectedNode.data.properties as Record<string, string>) || {};
      const mergedProps = { ...def.defaultProperties, ...existingProps };
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setProperties(mergedProps);
      setIsSaved(false);
    }
  }, [selectedNode]);

  if (!selectedNode) {
    return (
      <aside className="w-80 flex flex-col glass border-l border-border h-screen p-6 items-center justify-center text-center">
        <div className="h-16 w-16 rounded-full bg-white/5 flex items-center justify-center mb-4">
          <Info className="h-8 w-8 text-muted-foreground/30" />
        </div>
        <p className="text-sm text-muted-foreground font-medium">Select an entity to view its details</p>
      </aside>
    );
  }

  const type = selectedNode.data.type as EntityType;
  const definition = ENTITY_DEFINITIONS[type];
  const Icon = definition.icon;

  const handlePropChange = (key: string, value: string) => {
    setProperties(prev => ({ ...prev, [key]: value }));
    setIsSaved(false);
  };

  const handleSave = () => {
    const propKeys = Object.keys(properties);
    // Determine the main label based on critical properties
    const labelKey = propKeys.find(k => ['name', 'handle', 'domain', 'address', 'number', 'url'].includes(k)) || propKeys[0];
    const newLabel = properties[labelKey] || selectedNode.data.label;

    setNodes((nds) => 
      nds.map((node) => {
        if (node.id === selectedNode.id) {
          return {
            ...node,
            data: {
              ...node.data,
              label: newLabel,
              properties: properties,
            }
          };
        }
        return node;
      })
    );
    setIsSaved(true);
    setTimeout(() => setIsSaved(false), 2000);
  };

  return (
    <aside className="w-80 flex flex-col glass border-l border-border h-screen overflow-hidden">
      <div className="p-6 border-b border-border">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Settings className="h-4 w-4 text-accent" />
            <span className="text-[10px] font-bold uppercase tracking-widest text-accent">Entity Details</span>
          </div>
          <History className="h-4 w-4 text-muted-foreground cursor-pointer hover:text-white" />
        </div>
        
        <div className="flex items-center gap-4">
          <div 
            className="flex h-12 w-12 items-center justify-center rounded-xl"
            style={{ backgroundColor: `${definition.color}20`, border: `1px solid ${definition.color}40` }}
          >
            <Icon className="h-6 w-6" style={{ color: definition.color }} />
          </div>
          <div>
            <h2 className="text-lg font-bold text-white truncate w-40">{selectedNode.data.label as React.ReactNode}</h2>
            <p className="text-[11px] font-medium text-muted-foreground uppercase tracking-wider">{definition.label}</p>
          </div>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-6 custom-scrollbar">
        <div className="space-y-6">
          {/* Properties Section */}
          <section>
            <h3 className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground mb-4 flex items-center gap-2">
              <ChevronRight className="h-3 w-3 text-accent" /> Properties
            </h3>
            <div className="space-y-3">
              {Object.entries(properties).map(([key, value]) => (
                <div key={key}>
                  <label className="block text-[10px] font-medium text-muted-foreground uppercase mb-1">{key.replace('_', ' ')}</label>
                  <input 
                    type="text" 
                    value={value || ''}
                    onChange={(e) => handlePropChange(key, e.target.value)}
                    className="w-full bg-white/5 border border-white/10 rounded px-2 py-1.5 text-xs text-foreground outline-none focus:border-accent/50 focus:ring-1 focus:ring-accent/20 transition-all"
                  />
                </div>
              ))}
            </div>
          </section>

          {/* External Link Section */}
          {(selectedNode.data.metadata as Record<string, unknown>)?.url && (
            <section>
              <button 
                onClick={() => window.open((selectedNode.data.metadata as Record<string, unknown>)?.url as string, '_blank')}
                className="w-full flex items-center justify-center gap-2 py-2 bg-blue-500/10 hover:bg-blue-500/20 text-blue-400 text-xs font-bold rounded transition-all uppercase tracking-widest border border-blue-500/20"
              >
                <ExternalLink className="h-4 w-4" />
                Open External Profile
              </button>
            </section>
          )}

          {/* AI Bio Summary */}
          {(selectedNode.data.metadata as Record<string, unknown>)?.bio_summary && (
            <section>
              <h3 className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground mb-4 flex items-center gap-2">
                <ChevronRight className="h-3 w-3 text-accent" /> A.I. Bio Summary
              </h3>
              <div className="rounded-lg bg-accent/5 border border-accent/20 p-3">
                <p className="text-[11px] leading-relaxed text-foreground/80 italic">
                  "{(selectedNode.data.metadata as Record<string, unknown>)?.bio_summary as string}"
                </p>
              </div>
            </section>
          )}

          {/* Alias Linkage Rationale Section */}
          {type === 'alias' && (
            <>
              {(selectedNode.data.metadata as Record<string, unknown>)?.holistic_rationale && (
                <section>
                  <h3 className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground mb-4 flex items-center gap-2">
                    <ChevronRight className="h-3 w-3 text-accent" /> Forensic Linkage Rationale
                  </h3>
                  <div className="rounded-lg bg-accent/10 border border-accent/20 p-4 shadow-lg shadow-accent/5">
                    <p className="text-[11px] leading-relaxed text-foreground/90 italic border-l-2 border-accent/50 pl-3">
                      "{(selectedNode.data.metadata as Record<string, unknown>)?.holistic_rationale as string}"
                    </p>
                  </div>
                </section>
              )}

              {((selectedNode.data.metadata as Record<string, unknown>)?.linked_profiles as {platform: string, url: string}[])?.length > 0 && (
                <section>
                  <h3 className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground mb-4 flex items-center gap-2">
                    <ChevronRight className="h-3 w-3 text-accent" /> Identified Profiles
                  </h3>
                  <div className="grid grid-cols-1 gap-2">
                    {((selectedNode.data.metadata as Record<string, unknown>)?.linked_profiles as {platform: string, url: string}[]).map((profile, idx) => (
                      <button 
                        key={idx}
                        onClick={() => window.open(profile.url, '_blank')}
                        className="flex items-center justify-between p-2.5 bg-white/5 hover:bg-white/10 border border-white/10 rounded transition-all group"
                      >
                        <span className="text-[10px] font-bold uppercase tracking-widest text-foreground/80 group-hover:text-white">
                          {profile.platform}
                        </span>
                        <ExternalLink className="h-3 w-3 text-muted-foreground group-hover:text-accent" />
                      </button>
                    ))}
                  </div>
                </section>
              )}
            </>
          )}

          {/* Deep Pivot Traces Section */}
          {((selectedNode.data.metadata as Record<string, unknown>)?.verification_traces as string[])?.length > 0 && (
            <section>
              <h3 className="text-[11px] font-bold uppercase tracking-wider text-emerald-500 mb-4 flex items-center gap-2">
                <ChevronRight className="h-3 w-3 text-emerald-500" /> Deep Pivot Traces
              </h3>
              <div className="grid grid-cols-1 gap-2">
                {((selectedNode.data.metadata as Record<string, unknown>)?.verification_traces as string[]).map((traceUrl, idx) => (
                  <button 
                    key={idx}
                    onClick={() => window.open(traceUrl, '_blank')}
                    className="flex items-center justify-between p-2.5 bg-emerald-500/5 hover:bg-emerald-500/10 border border-emerald-500/20 rounded transition-all group"
                  >
                    <span className="text-[10px] font-bold tracking-wide text-foreground/80 group-hover:text-white truncate text-left max-w-[200px]" title={traceUrl}>
                      {traceUrl.replace(/^https?:\/\/(www\.)?/, '')}
                    </span>
                    <ExternalLink className="h-3 w-3 text-emerald-500/50 group-hover:text-emerald-400 flex-shrink-0" />
                  </button>
                ))}
              </div>
            </section>
          )}

          {/* Metadata Section */}
          <section>
            <h3 className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground mb-4 flex items-center gap-2">
              <ChevronRight className="h-3 w-3 text-accent" /> Metadata
            </h3>
            <div className="rounded-lg bg-white/5 p-3 space-y-2">
              <div className="flex justify-between text-[10px]">
                <span className="text-muted-foreground">Internal ID:</span>
                <span className="text-foreground/80 font-mono">{selectedNode.id}</span>
              </div>
              <div className="flex justify-between text-[10px]">
                <span className="text-muted-foreground">Confidence Score:</span>
                <span className="text-green-500 font-bold">{(selectedNode.data.metadata as Record<string, unknown>)?.confidence as string || 'Unknown'}</span>
              </div>
              
              {/* Oracle AI Metadata */}
              {(selectedNode.data.metadata as Record<string, unknown>)?.oracle_confidence && (
                <div className="flex justify-between text-[10px] bg-accent/10 p-1 rounded">
                  <span className="text-accent font-bold">Oracle Confidence:</span>
                  <span className="text-accent font-bold">{(selectedNode.data.metadata as Record<string, unknown>)?.oracle_confidence}%</span>
                </div>
              )}
              {(selectedNode.data.metadata as Record<string, unknown>)?.detected_name && (
                <div className="flex justify-between text-[10px]">
                  <span className="text-muted-foreground">Detected Name:</span>
                  <span className="text-foreground/80 font-semibold truncate max-w-[120px]" title={(selectedNode.data.metadata as Record<string, unknown>)?.detected_name as string}>{(selectedNode.data.metadata as Record<string, unknown>)?.detected_name as string}</span>
                </div>
              )}
              {(selectedNode.data.metadata as Record<string, unknown>)?.location && (
                <div className="flex justify-between text-[10px]">
                  <span className="text-muted-foreground">Location:</span>
                  <span className="text-foreground/80 truncate max-w-[120px]" title={(selectedNode.data.metadata as Record<string, unknown>)?.location as string}>{(selectedNode.data.metadata as Record<string, unknown>)?.location as string}</span>
                </div>
              )}
              {(selectedNode.data.metadata as Record<string, unknown>)?.occupation && (
                <div className="flex justify-between text-[10px]">
                  <span className="text-muted-foreground">Occupation:</span>
                  <span className="text-foreground/80 truncate max-w-[120px]" title={(selectedNode.data.metadata as Record<string, unknown>)?.occupation as string}>{(selectedNode.data.metadata as Record<string, unknown>)?.occupation as string}</span>
                </div>
              )}
              <div className="flex justify-between text-[10px]">
                <span className="text-muted-foreground">First Seen:</span>
                <span className="text-foreground/80">{(selectedNode.data.metadata as Record<string, unknown>)?.first_seen as string || new Date().toLocaleDateString()}</span>
              </div>
            </div>
          </section>
        </div>
      </div>

      <div className="p-4 border-t border-border">
        <button 
          onClick={handleSave}
          className={`w-full py-2 text-white text-xs font-bold rounded transition-all uppercase tracking-widest ${
            isSaved ? 'bg-emerald-500 hover:bg-emerald-600' : 'bg-accent hover:bg-accent/80'
          }`}
        >
          {isSaved ? 'Saved!' : 'Save Changes'}
        </button>
      </div>
    </aside>
  );
};

export default DetailPanel;
