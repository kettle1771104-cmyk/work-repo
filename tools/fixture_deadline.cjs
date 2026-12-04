'use strict';
async function deadline(stage,promise,ms){
  let timer;
  try{
    return await Promise.race([promise,new Promise((_,reject)=>{
      timer=setTimeout(()=>reject(new Error(stage+' timed out')),ms);
    })]);
  }finally{clearTimeout(timer);}
}
module.exports={deadline};
