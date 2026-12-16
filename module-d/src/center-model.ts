export type Material={id:string;name:string;sha:string;size:number}
export type Rev={v:number;at:string;by:string;author:string;source:string;file?:Material}
export type Rule=Rev&{form:string;due:string;contact:string;basis:string;accept:boolean}
export type Group={code:string;dept:string;term:string;uni:string;open:boolean;rules:Rule[]}
export type QueueItem={uid:string;code:string;group:string;status:string;receipt:string;attempts:number;via:string;basis:string;actor:string}
export type Schedule={v:number;at:string;actual:string;who:string;reason:string;queue:QueueItem[]}
export type Delivery=Rev&{criterion:string;title:string;result:string}
export type Project={code:string;title:string;term:string;level:number;goal:string;order:boolean;customer:string;deadline:string;
 schedule:Schedule[];deliveries:Delivery[];writable:boolean;team:string[];size:number;date:string;version:number}
export type Work=Rev&{title:string;proof:string;reviews:(Rev&{score:number;comment:string})[];grades:(Rev&{decision:string;review:number})[]}
export type Member={uid:string;code:string;uni:string;term:string;group:string;project:string;role:string;title:string;basis:string;mentor:string;
 requests:(Rev&{expert:string;due:string;done:boolean})[];practice?:{start:string;end:string;mentor:string;basis:string};work:Work[];projectInfo:Project}
export type Row={uid:string;code:string;group:string;project:string;reason:string;score:number|null;decision:string;work:number;review:number;grade:number;delivery:number}
export type Sheet={rows:Row[];verified:boolean;total:number;ready:number;draft?:{at:string;by:string;hash:string}}
export type Doc={id:number;group:string;rule:Rule;sent:string;received:string;source:string;receipt:string;hash:string;file?:Material}
export type Metrics={entries:number;active:number;waiting:number;per100:number|null;issued:number;timely:number;onTime:number|null}
export type Certificate={id:string;title:string;date:string;issuer:string;included:boolean;sample:boolean;file?:Material}
export type Portfolio={name:string;skills:string;about:string;entries:Record<string,{text:string;included:boolean}>;certificates:Certificate[]}
export type Exchange={id:string;group:string;student:string;sender:'student'|'chair'|'coord';at:string;received:string;title:string;file:Material}
export type Case={id:number;title:string;goal:string;skills:string;inn:string;status:'approved'|'pending'|'returned';reason:string;project:string;replies:{student:string;note:string;status:'pending'|'invited'|'declined'}[]}
export type CenterData={groups:Record<string,Group>;full:boolean;members:Member[];projects:Project[];orders:Project[];
 portfolio:Portfolio;exchange:Exchange[];cases?:Case[];inn?:string;
 archives:Member[];sheets:Record<string,Sheet>;docs:Doc[];imports:{at:string;added:number;duplicates:number;total:number}[];
 metrics:Metrics;measurements:{group:string;active:number;wait:number;n:number;at:string}[]}
export const dt=(s:string)=>s?s.slice(0,10).split('-').reverse().join('.')+' · '+s.slice(11,16):'—'
export const desc=<T,>(v:T[])=>v.slice().reverse()
export const last=<T,>(v:T[]):T=>v[v.length-1]
export type FormName='rules'|'group'|'project'|'move'|'reserve'|'actual'|'practice'|'work'|'request'|'grade'|'review'|'delivery'|'issue'|'receive'|'time'|'complete'
export type FormInfo={name:FormName;row?:QueueItem;doc?:Doc}
export type Section='home'|'groups'|'import'|'project'|'people'|'sheet'|'stats'|'documents'|'cases'
