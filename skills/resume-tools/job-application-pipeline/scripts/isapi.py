import json, os, sys
import ist

TPL = r"""
(function(){ try {
 var tok=localStorage.getItem('authToken');
 var x=new XMLHttpRequest(); x.open('POST','https://web.production.interstride.com/api/v1/jobs/search',false);
 x.setRequestHeader('Content-Type','application/json'); x.setRequestHeader('Authorization',tok);
 x.send(JSON.stringify(%s));
 return x.status===200 ? x.responseText : JSON.stringify({status:x.status, body:x.responseText.slice(0,500)});
} catch(e){ return JSON.stringify({err:String(e)}); } })()
"""


def search(body):
    raw = ist.run_js(TPL % json.dumps(body))
    return json.loads(raw)


if __name__ == "__main__":
    base = {"search": "software engineer", "keyword": "software engineer", "country": "us", "sort": "date", "page": 1}
    tests = [
        {},
        {"job_type": ["full_time"]},
        {"employment_type": ["full_time"]},
        {"experience": ["intermediate_level", "entry_level"]},
        {"publish_date": "7"},
        {"publish_date": "last_7_days"},
        {"per_page": 100},
        {"search_type": "top_1000_employers"},
        {"category": "top_1000_employers"},
    ]
    for t in tests:
        r = search(dict(base, **t))
        d = r.get("data", {})
        print(t, "->", r.get("status"), d.get("total_jobs"), len(d.get("jobs", [])), (r.get("body") or "")[:120])
    j = search(base)["data"]["jobs"][0]
    print(sorted(j.keys()))
