// Cloudflare asset-first routing remains unchanged except for five exact legacy aliases.
import {aliases} from './canonical-aliases.mjs';
const paths=new Set(aliases);
export default {
  async fetch(request,env) {
    const url=new URL(request.url);
    if ((request.method==='GET'||request.method==='HEAD') &&
        paths.has(url.pathname) &&
        ['nexdo.tech','get.nexdo.tech','www.nexdo.tech'].includes(url.hostname)) {
      const target=new URL('https://nexdo.tech');
      target.pathname=url.pathname.slice(0,-5);
      target.search=url.search;
      return Response.redirect(target.href,301);
    }
    return env.ASSETS.fetch(request);
  }
};
