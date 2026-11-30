const assert=require('node:assert/strict');
const fs=require('node:fs');
const {SmartDigitalRpc}=require('../../scripts/n8n_custom/n8n-nodes-smartdigital/dist/SmartDigitalRpc.node.js');
(async()=>{
 for(const file of ['workflow_n8n_odoo.json','workflow_n8n_odoo_demo.json']){
  const w=JSON.parse(fs.readFileSync('workflows/'+file));
  for(const kind of ['welcome','notification','followup']){
   const reserve=w.nodes.find(n=>n.name==='Reserver '+kind);
   assert.equal(reserve.parameters.method,'sd_reserve_delivery');
   const unknown=w.nodes.find(n=>n.name==='Resultat SMTP inconnu '+kind);
   assert.equal(unknown.parameters.outcome,'unknown');
  }
  for(const n of w.nodes.filter(n=>n.type.endsWith('.emailSend'))){
   assert.equal(n.onError,'continueErrorOutput');
   const target=w.connections[n.name].main[0][0].node;
   assert.equal(w.nodes.find(n=>n.name===target).parameters.method,'sd_finish_delivery');
  }
 }
 const calls=[];
 const context={getCredentials:async()=>({url:'http://odoo',db:'test',username:'tech',password:'test-only'}),
  helpers:{httpRequest:async r=>{calls.push(r.body.params);return {result:calls.length===1?7:42};}},
  getInputData:()=>[{json:{}}],getNodeParameter:(k)=>({method:'sd_reserve_delivery',leadId:12,kind:'welcome'}[k])};
 const result=await SmartDigitalRpc.prototype.execute.call(context);
 assert.equal(result[0][0].json.result,42);
 assert.equal(calls[1].args[4],'sd_reserve_delivery');
 context.helpers.httpRequest=async()=>{throw Error('secret detail');};
 await assert.rejects(()=>SmartDigitalRpc.prototype.execute.call(context),/transport unavailable/);
 context.helpers.httpRequest=async()=>({error:{message:'private detail'}});
 await assert.rejects(()=>SmartDigitalRpc.prototype.execute.call(context),/RPC rejected/);
 console.log('Reservation wiring, RPC arguments and fail-closed errors: PASS');
})().catch(e=>{console.error(e);process.exit(1)});
