import React, { useState, useCallback, useRef } from 'react';
import {
  ReactFlow,
  MiniMap,
  Controls,
  Background,
  useNodesState,
  useEdgesState,
  addEdge,
  type Connection,
  type Edge,
  type ReactFlowInstance,
  Panel,
  type Node,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';

import OSINTNode from './OSINTNode';
import ContextMenu from './ContextMenu';
import { ENTITY_DEFINITIONS, type EntityType } from '../types/entities';
import { getLayoutedElements } from '../utils/layout';

const nodeTypes = {
  osintNode: OSINTNode,
};

const initialNodes: Node[] = [];

const initialEdges: Edge[] = [];

let id = 0;
const getId = () => `node_${id++}`;

const Graph = ({ onSelectNode }: { onSelectNode: (node: Node | null) => void }) => {
  const reactFlowWrapper = useRef<HTMLDivElement>(null);
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);
  const [reactFlowInstance, setReactFlowInstance] = useState<ReactFlowInstance | null>(null);
  const [menu, setMenu] = useState<{ id: string; top: number; left: number; right: number; bottom: number; data: Record<string, unknown> } | null>(null);

  const onConnect = useCallback(
    (params: Connection) => setEdges((eds) => addEdge({ ...params, animated: true }, eds)),
    [setEdges]
  );

  const onNodeClick = useCallback((_: React.MouseEvent, node: Node) => {
    onSelectNode(node);
    setMenu(null);
  }, [onSelectNode]);

  const onPaneClick = useCallback(() => {
    onSelectNode(null);
    setMenu(null);
  }, [onSelectNode]);

  const onNodeContextMenu = useCallback(
    (event: React.MouseEvent, node: Node) => {
      event.preventDefault();

      if (!reactFlowWrapper.current) return;
      const pane = reactFlowWrapper.current.getBoundingClientRect();

      setMenu({
        id: node.id,
        top: event.clientY < pane.height - 200 ? event.clientY : undefined,
        left: event.clientX < pane.width - 200 ? event.clientX : undefined,
        right: event.clientX >= pane.width - 200 ? pane.width - event.clientX : undefined,
        bottom: event.clientY >= pane.height - 200 ? pane.height - event.clientY : undefined,
        data: node.data,
      });
    },
    [setMenu]
  );

  const onDragOver = useCallback((event: React.DragEvent) => {
    event.preventDefault();
    event.dataTransfer.dropEffect = 'move';
  }, []);

  const onDrop = useCallback(
    (event: React.DragEvent) => {
      event.preventDefault();

      if (!reactFlowWrapper.current || !reactFlowInstance) return;

      const type = event.dataTransfer.getData('application/reactflow') as EntityType;

      if (typeof type === 'undefined' || !type) return;

      const position = reactFlowInstance.screenToFlowPosition({
        x: event.clientX,
        y: event.clientY,
      });

      const newNode = {
        id: getId(),
        type: 'osintNode',
        position,
        data: { type, label: `New ${ENTITY_DEFINITIONS[type].label}`, status: 'ready' },
      };

      setNodes((nds) => nds.concat(newNode));
    },
    [reactFlowInstance, setNodes]
  );

  const onLayout = useCallback(() => {
    const { nodes: layoutedNodes, edges: layoutedEdges } = getLayoutedElements(
      nodes,
      edges
    );

    setNodes([...layoutedNodes]);
    setEdges([...layoutedEdges]);
    
    // Fit view after a short delay to allow React Flow to render
    setTimeout(() => {
      if (reactFlowInstance) {
        reactFlowInstance.fitView({ padding: 0.2, duration: 800 });
      }
    }, 50);
  }, [nodes, edges, setNodes, setEdges, reactFlowInstance]);

  const onExport = useCallback(() => {
    const graphData = { nodes, edges };
    const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(graphData));
    const downloadAnchorNode = document.createElement('a');
    downloadAnchorNode.setAttribute("href",     dataStr);
    downloadAnchorNode.setAttribute("download", "idexis_graph.json");
    document.body.appendChild(downloadAnchorNode);
    downloadAnchorNode.click();
    downloadAnchorNode.remove();
  }, [nodes, edges]);

  const onImport = useCallback((event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (e) => {
      try {
        const content = e.target?.result as string;
        const parsed = JSON.parse(content);
        if (parsed.nodes && parsed.edges) {
          setNodes(parsed.nodes);
          setEdges(parsed.edges);
          setTimeout(() => {
            if (reactFlowInstance) {
              reactFlowInstance.fitView({ padding: 0.2, duration: 800 });
            }
          }, 50);
        }
      } catch (err) {
        console.error("Failed to parse graph file", err);
      }
    };
    reader.readAsText(file);
    // Reset the input
    event.target.value = '';
  }, [setNodes, setEdges, reactFlowInstance]);

  return (
    <div className="flex-1 h-screen relative" ref={reactFlowWrapper}>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        onInit={setReactFlowInstance}
        onDrop={onDrop}
        onDragOver={onDragOver}
        onNodeClick={onNodeClick}
        onNodeContextMenu={onNodeContextMenu}
        onPaneClick={onPaneClick}
        nodeTypes={nodeTypes}
        fitView
      >
        <Controls position="bottom-right" showInteractive={false} />
        <MiniMap 
          style={{ backgroundColor: '#121214', border: '1px solid rgba(255,255,255,0.1)' }} 
          maskColor="rgba(0, 0, 0, 0.3)"
          nodeColor={(n) => {
            const def = ENTITY_DEFINITIONS[n.data.type as EntityType];
            return def ? def.color : '#3b82f6';
          }}
        />
        <Background gap={20} color="#27272a" />
        
        {menu && <ContextMenu onClick={() => setMenu(null)} {...menu} />}

        <Panel position="top-right" className="glass p-3 rounded-lg flex gap-2">
          <button 
            onClick={onLayout}
            className="px-3 py-1.5 rounded bg-white/5 text-[11px] font-bold uppercase tracking-wider text-white hover:bg-white/10 transition-colors border border-white/10"
          >
            Auto Layout
          </button>
          
          <label className="px-3 py-1.5 rounded bg-white/5 text-[11px] font-bold uppercase tracking-wider text-white hover:bg-white/10 transition-colors border border-white/10 cursor-pointer">
            Import Graph
            <input 
              type="file" 
              accept=".json" 
              onChange={onImport} 
              className="hidden" 
            />
          </label>
          
          <button 
            onClick={onExport}
            className="px-3 py-1.5 rounded bg-white/5 text-[11px] font-bold uppercase tracking-wider text-white hover:bg-white/10 transition-colors border border-white/10"
          >
            Export Graph
          </button>
        </Panel>
      </ReactFlow>
    </div>
  );
};

export default Graph;
