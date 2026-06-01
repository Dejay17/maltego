import { type LucideIcon, User, Globe, Mail, Phone, Cpu, Shield, Share2, Database } from 'lucide-react';

export type EntityType = 'person' | 'domain' | 'email' | 'phone' | 'ip' | 'alias' | 'social' | 'organization' | 'breach';

export interface EntityDefinition {
  type: EntityType;
  label: string;
  icon: LucideIcon;
  color: string;
  defaultProperties: Record<string, string>;
}

export const ENTITY_DEFINITIONS: Record<EntityType, EntityDefinition> = {
  person: {
    type: 'person',
    label: 'Person',
    icon: User,
    color: '#3b82f6',
    defaultProperties: { name: '', age: '', gender: '', location: '' }
  },
  domain: {
    type: 'domain',
    label: 'Domain',
    icon: Globe,
    color: '#10b981',
    defaultProperties: { domain: '', registrar: '', creation_date: '' }
  },
  email: {
    type: 'email',
    label: 'Email',
    icon: Mail,
    color: '#f59e0b',
    defaultProperties: { address: '', provider: '' }
  },
  phone: {
    type: 'phone',
    label: 'Phone',
    icon: Phone,
    color: '#ef4444',
    defaultProperties: { number: '', carrier: '', country: '' }
  },
  ip: {
    type: 'ip',
    label: 'IP Address',
    icon: Cpu,
    color: '#8b5cf6',
    defaultProperties: { address: '', asn: '', isp: '', location: '' }
  },
  alias: {
    type: 'alias',
    label: 'Alias',
    icon: Shield,
    color: '#6366f1',
    defaultProperties: { handle: '', platform: '' }
  },
  social: {
    type: 'social',
    label: 'Social Profile',
    icon: Share2,
    color: '#ec4899',
    defaultProperties: { url: '', followers: '' }
  },
  organization: {
    type: 'organization',
    label: 'Organization',
    icon: Shield,
    color: '#f43f5e',
    defaultProperties: { name: '', industry: '', headquarters: '' }
  },
  breach: {
    type: 'breach',
    label: 'Data Breach',
    icon: Database,
    color: '#991b1b',
    defaultProperties: { source: '', date: '', exposed_data: '' }
  }
};
