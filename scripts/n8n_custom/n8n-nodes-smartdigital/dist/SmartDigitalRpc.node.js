"use strict";
class SmartDigitalRpc {
 constructor() {
  this.description = {displayName:'SmartDigital Reservation',name:'smartDigitalRpc',group:['transform'],version:1,description:'Odoo transactional delivery contract',defaults:{name:'SmartDigital Reservation'},inputs:['main'],outputs:['main'],credentials:[{name:'odooApi',required:true}],properties:[
   {displayName:'Method',name:'method',type:'options',options:[{name:'Reserve',value:'sd_reserve_delivery'},{name:'Finish',value:'sd_finish_delivery'}],default:'sd_reserve_delivery'},
   {displayName:'Lead ID',name:'leadId',type:'number',default:0},
   {displayName:'Kind',name:'kind',type:'string',default:'welcome'},
   {displayName:'Reservation ID',name:'reservationId',type:'number',default:0},
   {displayName:'Outcome',name:'outcome',type:'string',default:'sent'}]};
 }
 async execute() {
  const c=await this.getCredentials('odooApi');
  const rpc=async(service,method,args)=>{
   let res;
   try { res=await this.helpers.httpRequest({method:'POST',url:c.url.replace(/\/$/,'')+'/jsonrpc',body:{jsonrpc:'2.0',method:'call',params:{service,method,args},id:1},json:true,timeout:15000}); }
   catch { throw new Error('Odoo transport unavailable; delivery remains blocked'); }
   if(res.error) throw new Error('Odoo RPC rejected request; delivery remains blocked');
   return res.result;
  };
  const uid=await rpc('common','authenticate',[c.db,c.username,c.password,{}]);
  if(!uid) throw new Error('Odoo authentication refused');
  const out=[];
  for(let i=0;i<this.getInputData().length;i++) {
   const lead=Number(this.getNodeParameter('leadId',i));
   const method=this.getNodeParameter('method',i);
   if(!['sd_reserve_delivery','sd_finish_delivery'].includes(method)) throw new Error('Unsupported method');
   const args=method==='sd_reserve_delivery'?[[lead],this.getNodeParameter('kind',i)]:[[lead],Number(this.getNodeParameter('reservationId',i)),this.getNodeParameter('outcome',i)];
   const result=await rpc('object','execute_kw',[c.db,uid,c.password,'crm.lead',method,args,{}]);
   out.push({json:{lead_id:lead,result},pairedItem:{item:i}});
  }
  return [out];
 }
}
exports.SmartDigitalRpc=SmartDigitalRpc;
