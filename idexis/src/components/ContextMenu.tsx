import React, { useCallback } from 'react';
import { useReactFlow } from '@xyflow/react';
import { ENTITY_DEFINITIONS, type EntityType } from '../types/entities';
import { Zap, ExternalLink, Trash2, Copy, Layers, Globe } from 'lucide-react';

interface ContextMenuProps {
  id: string;
  top: number;
  left: number;
  right: number;
  bottom: number;
  data: Record<string, unknown>;
  onClick: () => void;
}

export default function ContextMenu({
  id,
  top,
  left,
  right,
  bottom,
  data,
  onClick,
}: ContextMenuProps) {
  const { setNodes, setEdges } = useReactFlow();

  const type = data.type as EntityType;
  const definition = ENTITY_DEFINITIONS[type];
  
  const isIdentity = ['person', 'alias', 'email', 'phone'].includes(type);
  const isDomain = type === 'domain';
  const isIP = type === 'ip';

  const duplicateNode = useCallback(() => {
    setNodes((nodes) => {
      const node = nodes.find((n) => n.id === id);
      if (!node) return nodes;

      const newNode = {
        ...node,
        id: `${node.id}-copy-${Date.now()}`,
        position: { x: node.position.x + 50, y: node.position.y + 50 },
        selected: false,
      };

      return [...nodes, newNode];
    });
    onClick();
  }, [id, setNodes, onClick]);

  const deleteNode = useCallback(() => {
    setNodes((nodes) => nodes.filter((node) => node.id !== id));
    setEdges((edges) => edges.filter((edge) => edge.source !== id && edge.target !== id));
    onClick();
  }, [id, setNodes, setEdges, onClick]);

  // REAL Transform: Calling the IDEXIS Backend
  const runTransform = useCallback(async (transformId: string) => {
    // Set loading status on the source node
    setNodes((nodes) => nodes.map((n) => n.id === id ? { ...n, data: { ...n.data, status: 'loading' } } : n));
    
    try {
      const response = await fetch('http://localhost:5000/api/graph/transform', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          nodeId: id,
          type: data.type,
          value: data.label,
          transform: transformId,
        }),
      });

      const result = await response.json();

      if (result.nodes && result.nodes.length > 0) {
        const newNodes = result.nodes.map((node: Record<string, unknown>, i: number) => ({
          id: `node-${Date.now()}-${i}`,
          type: 'osintNode',
          position: { 
            x: data.position ? data.position.x + (i * 100) : (Math.random() * 500), 
            y: data.position ? data.position.y + 150 : (Math.random() * 500) 
          },
          data: { 
            type: node.type, 
            label: node.label, 
            status: 'ready',
            metadata: node.metadata 
          },
        }));

        setNodes((nodes) => [
          ...nodes.map((n) => n.id === id ? { ...n, data: { ...n.data, status: 'ready' } } : n),
          ...newNodes
        ]);

        if (result.edges && result.edges.length > 0) {
          const newEdges = result.edges.map((e: { source: string, target: string, label: string }, i: number) => ({
            id: `edge-${e.source}-${e.target}-${Date.now()}-${i}`,
            source: e.source === 'TARGET' ? id : e.source,
            target: e.target,
            label: e.label,
            animated: true,
            style: { stroke: definition.color }
          }));
          setEdges((eds) => [...eds, ...newEdges]);
        } else {
          setEdges((eds) => [
            ...eds,
            ...newNodes.map((nn: { id: string }) => ({
              id: `edge-${id}-${nn.id}`,
              source: id,
              target: nn.id,
              animated: true,
              style: { stroke: definition.color }
            }))
          ]);
        }
      } else {
        // No results found
        setNodes((nodes) => nodes.map((n) => n.id === id ? { ...n, data: { ...n.data, status: 'ready' } } : n));
      }
    } catch (error) {
      console.error('Transform failed:', error);
      setNodes((nodes) => nodes.map((n) => n.id === id ? { ...n, data: { ...n.data, status: 'ready' } } : n));
    }
    
    onClick();
  }, [id, data, setNodes, setEdges, definition.color, onClick]);

  return (
    <div
      style={{ top, left, right, bottom }}
      className="absolute z-50 w-64 glass rounded-xl shadow-2xl border border-white/10 overflow-hidden"
      onClick={onClick}
    >
      <div className="p-3 border-b border-white/5 bg-white/5">
        <p className="text-[10px] font-bold uppercase tracking-widest text-accent">Transforms</p>
      </div>

      <div className="py-1">
        {isIdentity && (
          <button 
            onClick={() => runTransform('global_sweep')}
            className="w-full flex items-center justify-between px-4 py-2 text-xs text-foreground/80 hover:bg-accent hover:text-white transition-colors"
          >
            <div className="flex items-center gap-3">
              <Globe className="h-3.5 w-3.5" />
              <span className="font-bold">Global OSINT Sweep</span>
            </div>
            <span className="text-[9px] text-accent/80 uppercase">Deep</span>
          </button>
        )}

        {(isIdentity || isDomain) && (
          <button 
            onClick={() => runTransform('to_social')}
            className="w-full flex items-center justify-between px-4 py-2 text-xs text-foreground/80 hover:bg-accent hover:text-white transition-colors"
          >
            <div className="flex items-center gap-3">
              <Layers className="h-3.5 w-3.5" />
              <span>Map Social Handles</span>
            </div>
          </button>
        )}

        {isDomain && (
          <button 
            onClick={() => runTransform('to_ip')}
            className="w-full flex items-center justify-between px-4 py-2 text-xs text-foreground/80 hover:bg-accent hover:text-white transition-colors"
          >
            <div className="flex items-center gap-3">
              <Zap className="h-3.5 w-3.5" />
              <span>To IP Address</span>
            </div>
            <span className="text-[9px] opacity-50 uppercase">Fast</span>
          </button>
        )}

        {(isIdentity || isDomain || type === 'organisation') && (
          <button 
            onClick={() => runTransform('to_email')}
            className="w-full flex items-center justify-between px-4 py-2 text-xs text-foreground/80 hover:bg-accent hover:text-white transition-colors"
          >
            <div className="flex items-center gap-3">
              <ExternalLink className="h-3.5 w-3.5" />
              <span>To Related Emails</span>
            </div>
          </button>
        )}
      </div>

      <div className="p-2 border-t border-white/5 bg-white/5 flex gap-1">
        <button 
          onClick={duplicateNode}
          className="flex-1 flex items-center justify-center p-2 rounded hover:bg-white/10 transition-colors"
          title="Duplicate"
        >
          <Copy className="h-4 w-4 text-muted-foreground" />
        </button>
        <button 
          onClick={deleteNode}
          className="flex-1 flex items-center justify-center p-2 rounded hover:bg-red-500/20 group transition-colors"
          title="Delete"
        >
          <Trash2 className="h-4 w-4 text-muted-foreground group-hover:text-red-500" />
        </button>
      </div>
    </div>
  );
}
