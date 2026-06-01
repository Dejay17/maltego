import React, { memo } from 'react';
import { Handle, Position, type NodeProps } from '@xyflow/react';
import { ENTITY_DEFINITIONS, type EntityType } from '../types/entities';
import { clsx } from 'clsx';

const OSINTNode = ({ data, selected }: NodeProps) => {
  const entityType = (data.type as EntityType) || 'person';
  const definition = ENTITY_DEFINITIONS[entityType];
  const Icon = definition.icon;

  return (
    <div className={clsx(
      "group relative flex flex-col items-center justify-center p-2 transition-all duration-200",
      selected ? "scale-110" : "hover:scale-105"
    )}>
      {/* Selection Ring */}
      {selected && (
        <div className="absolute inset-0 -m-1 rounded-xl border-2 border-accent animate-pulse" />
      )}

      {/* Node Body */}
      <div 
        className="relative flex h-14 w-14 items-center justify-center rounded-xl glass shadow-2xl transition-all duration-300 group-hover:shadow-accent/20"
        style={{ borderColor: selected ? definition.color : 'rgba(255,255,255,0.1)' }}
      >
        <Icon 
          className="h-7 w-7 transition-colors duration-300" 
          style={{ color: definition.color }} 
        />
        
        {/* Status indicator */}
        {data.status === 'loading' && (
          <div className="absolute -top-1 -right-1 h-3 w-3 animate-spin rounded-full border-2 border-accent border-t-transparent" />
        )}
      </div>

      {/* Label */}
      <div className="mt-2 text-center">
        <div className="text-[11px] font-bold uppercase tracking-wider text-accent/80">
          {definition.label}
        </div>
        <div className="max-w-[120px] truncate text-[13px] font-medium text-foreground/90">
          {data.label || 'New Entity'}
        </div>
      </div>

      {/* Handles */}
      <Handle 
        type="target" 
        position={Position.Top} 
        className="!h-2 !w-2 !border-none !bg-accent/50 hover:!bg-accent" 
      />
      <Handle 
        type="source" 
        position={Position.Bottom} 
        className="!h-2 !w-2 !border-none !bg-accent/50 hover:!bg-accent" 
      />
    </div>
  );
};

export default memo(OSINTNode);
