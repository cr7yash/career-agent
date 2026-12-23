import isapi, json, time, os
OUT='is_jobs.json'
allj=json.load(open(OUT)) if os.path.exists(OUT) else {}
Q=["software engineer","full stack engineer","AI engineer","forward deployed engineer","machine learning engineer","applied AI engineer","backend engineer","frontend engineer","solutions engineer","generative AI engineer","agentic AI","LLM engineer","software developer","new grad software engineer"]
for q in Q:
    b={"search":q,"keyword":q,"country":"us","sort":"date","job_type":["full_time"],"publish_date":"7"}
    p=1; n=0
    while True:
        d=isapi.search(dict(b,page=p)).get('data',{})
        for j in d.get('jobs',[]):
            k=str(j['id'])
            if k not in allj:
                j['_q']=[q]; allj[k]=j; n+=1
            elif q not in allj[k]['_q']: allj[k]['_q'].append(q)
        if p>=d.get('total_pages',0) or p>=60: break
        p+=1; time.sleep(0.8)
    json.dump(allj,open(OUT,'w'))
    print(q, 'total', d.get('total_jobs'), 'new', n, 'cum', len(allj), flush=True)
