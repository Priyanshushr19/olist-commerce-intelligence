function compute([from,to,state,cat,seller]){
 const active=cat>=0||seller>=0, items=D.i, match=r=>(cat<0||r[2]===cat)&&(seller<0||r[3]===seller), hits=active?new Set(items.filter(match).map(r=>r[0])):null, lo=D.dates.indexOf(from),hi=D.dates.indexOf(to), delivered=D.statuses.indexOf('delivered');
 const m={orders:0,statuses:D.statuses.map(()=>0),delivered:0,canceled:0,gross:0,paid:0,merch:0,freight:0,customers:0,repeat:0,actual:0,late:0,lateDays:0,missing:0,deliveryN:0,delivery:0,negative:0,dispatchN:0,dispatch:0,reviewN:0,review:0,lines:0,itemGross:0,comments:0};
 const ids=new Set(), people=new Map(), months=new Map(), regions=new Map(), categories=new Map(), sellers=new Map(), products=new Map(), reviews=new Map();
 const bump=(map,key,val)=>map.set(key,(map.get(key)||0)+val);
 D.o.forEach((r,j)=>{const [day,person,st,stat,g,p,v,f,l,delivery,dispatch,review,comment]=r; const dt=D.dates[day]; if(dt<from||dt>to||(state>=0&&st!==state)||(hits&&!hits.has(j)))return;
 m.orders++;m.statuses[stat]++; if(stat!==delivered)return; ids.add(j);m.delivered++; m.gross+=g;m.paid+=p;m.merch+=v;m.freight+=f;bump(months,dt.slice(0,7),g);bump(people,person,1);if(!regions.has(st))regions.set(st,new Set());regions.get(st).add(person);
 if(l===null)m.missing++;else{m.actual++;if(l>0){m.late++;m.lateDays+=l;}}if(delivery!==null){m.deliveryN++;m.delivery+=delivery;}if(dispatch!==null){if(dispatch<0)m.negative++;else{m.dispatchN++;m.dispatch+=dispatch;}}if(review!==null){m.reviewN++;m.review+=review;bump(reviews,review,1);}m.comments+=comment;
 });
 m.canceled=m.statuses[D.statuses.indexOf('canceled')];m.customers=people.size; for(const n of people.values())if(n>=2)m.repeat++;
 for(const r of items){if(!ids.has(r[0])||!match(r))continue; m.lines++;m.itemGross+=r[4]; for(const [map,k] of [[products,r[1]],[categories,r[2]],[sellers,r[3]]]){if(!map.has(k))map.set(k,{value:0,lines:0,orders:new Set()});const a=map.get(k);a.value+=r[4];a.lines++;a.orders.add(r[0]);}}
 const payment=new Map();for(const j of ids)bump(payment,D.payment[j],1);
 m.newCustomers=0;m.lifetime=0;for(const person of people.keys()){const first=D.first[person];if(first>=from&&first<=to)m.newCustomers++;m.lifetime+=D.lifetime[person];}
 return {m,months,regions,categories,sellers,products,reviews,payment};
}
