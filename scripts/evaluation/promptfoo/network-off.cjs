// Replay CLI has no network capability, even if a dependency tries telemetry/update checks.
const fail=()=>{throw new Error('EVALUATION_NETWORK_DISABLED');};
for (const name of ['http','https']) { const m=require('node:'+name);m.request=fail;m.get=fail; }
require('node:net').connect=fail;require('node:net').createConnection=fail;
require('node:net').Socket.prototype.connect=fail;require('node:tls').connect=fail;
globalThis.fetch=fail;
