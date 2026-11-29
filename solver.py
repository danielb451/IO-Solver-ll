import math, heapq
import numpy as np
from scipy.optimize import linprog
from scipy.special import logsumexp

def arr(x):
    a=np.asarray(x,dtype=float)
    if not np.all(np.isfinite(a)): raise ValueError("Los datos deben ser finitos.")
    return a
def check(b,msg):
    if not b: raise ValueError(msg)
def integer(x,lo=0,hi=10000):
    x=float(x); check(x.is_integer() and lo<=x<=hi,f"Se requiere un entero entre {lo} y {hi}."); return int(x)
def result(title,metrics,steps,tables=(),chart=None,graph=None):
    return dict(title=title,metrics=metrics,steps=steps,tables=list(tables),chart=chart,graph=graph)
def tab(title,columns,rows): return dict(title=title,columns=columns,rows=list(rows))
def step(title,formula,detail): return dict(title=title,formula=formula,detail=detail)
def opt(c,A,b,E,f,bounds):
    r=linprog(c,A_ub=A or None,b_ub=b or None,A_eq=E or None,b_eq=f or None,bounds=bounds,method='highs')
    check(r.success,"No se obtuvo solución óptima: "+{2:"modelo inviable",3:"modelo no acotado"}.get(r.status,r.message))
    return r
def goals(d):
    names=d['variables']; n=len(names); goals=d['metas']; m=len(goals)
    check(n>0 and m>0 and n<=100 and m<=100,"Define variables y metas (máximo 100).")
    A=[]; b=[]; E=[]; f=[]; costs={}; rows=[]; k=n+2*m
    for r in d['restricciones']:
        a=arr(r[:-2]).tolist(); op=r[-2]; rhs=float(r[-1]); check(len(a)==n,"Coeficientes incorrectos.")
        a += [0]*(2*m)
        if op=='=': E.append(a); f.append(rhs)
        elif op=='<=': A.append(a); b.append(rhs)
        elif op=='>=': A.append([-v for v in a]); b.append(-rhs)
        else: raise ValueError("Operador inválido.")
    for i,r in enumerate(goals):
        a=arr(r[:-3]).tolist(); op=r[-3]; target=float(r[-2]); weight=float(r[-1])
        check(len(a)==n and op in ['<=','>=','='] and weight>0,"Meta inválida.")
        v=a+[0]*(2*m); v[n+2*i]=1; v[n+2*i+1]=-1; E.append(v); f.append(target)
        priority=integer(weight,1,100) if d['modo']=='prioritaria' else 0
        c=costs.setdefault(priority,np.zeros(k))
        if op in ['>=','=']: c[n+2*i]=1 if priority else weight
        if op in ['<=','=']: c[n+2*i+1]=1 if priority else weight
    steps=[step("Formulación","aᵢx + dᵢ⁻ − dᵢ⁺ = bᵢ","Cada meta tiene dos desviaciones no negativas. Se penaliza únicamente la desviación no deseada.")]
    for p,c in sorted(costs.items()):
        sol=opt(c,A,b,E,f,[(0,None)]*k)
        value=float(c@sol.x)
        steps.append(step(f"Optimización {'prioridad '+str(p) if p else 'ponderada'}","min Z = Σ penalizaciones",f"Óptimo: {value:.8g}."))
        if p: E.append(c.tolist()); f.append(value)
    x=sol.x
    for i,r in enumerate(goals):
        actual=float(arr(r[:-3])@x[:n]); rows.append([i+1,r[-3],r[-2],actual,max(0,float(r[-2])-actual),max(0,actual-float(r[-2]))])
    return result("Solución de programación por metas",dict(zip(names,x[:n])),steps,[tab("Cumplimiento de metas",["Meta","Tipo","Objetivo","Real","d⁻","d⁺"],rows)])
def network(d):
    mode=d['modelo']; edges=d['arcos']; nodes=list(dict.fromkeys([str(x) for r in edges for x in r[:2]]))
    check(0<len(edges)<=500,"Ingresa entre 1 y 500 arcos.")
    es=[(str(r[0]),str(r[1]),float(r[2])) for r in edges]; check(all(math.isfinite(w) and w>=0 for _,_,w in es),"Pesos no negativos requeridos.")
    s=str(d['origen']); t=str(d['destino']); trace=[]; chosen=[]; metrics={}
    if mode=='ruta':
        check(s in nodes and t in nodes,"Origen o destino inexistente.")
        dist={s:0}; prev={}; q=[(0,s)]; done=set()
        while q:
            v,u=heapq.heappop(q)
            if u in done: continue
            done.add(u)
            for i,(a,b,w) in enumerate(es):
                if a==u: z=b
                elif not d['dirigida'] and b==u: z=a
                else: continue
                if v+w<dist.get(z,math.inf): dist[z]=v+w; prev[z]=(u,i); heapq.heappush(q,(v+w,z))
            trace.append([u,v,", ".join(f"{n}: {dist[n]:g}" for n in nodes if n in dist)])
        check(t in dist,"No existe ruta.")
        path=[t]
        while path[-1]!=s:
            u,i=prev[path[-1]]; chosen.append(i); path.append(u)
        metrics={"Distancia mínima":dist[t],"Ruta":" → ".join(path[::-1])}
        tables=[tab("Iteraciones Dijkstra",["Nodo fijo","Distancia","Etiquetas"],trace)]
        formula="d(v) = min(d(v), d(u) + w(u,v))"
    elif mode in ['arbol','comunicacion']:
        check(s in nodes,"Origen inexistente.")
        seen={s}; total=0
        while len(seen)<len(nodes):
            options=[(w,i,a,b) for i,(a,b,w) in enumerate(es) if (a in seen)!=(b in seen)]
            check(options,"La red no es conexa.")
            w,i,a,b=min(options); seen.update([a,b]); chosen.append(i); total+=w; trace.append([a,b,w,total])
        metrics={"Costo mínimo":total,"Conexiones":len(chosen)}; tables=[tab("Iteraciones Prim",["Desde","Hasta","Costo","Acumulado"],trace)]; formula="Elegir el arco mínimo que conecta el árbol con un nodo externo."
    else:
        check(mode in ['flujo','trasbordo'],"Modelo desconocido.")
        n=len(es); balances={str(r[0]):float(r[1]) for r in d.get('balances',[])}
        E=[]; f=[]
        if mode=='flujo':
            check(s in nodes and t in nodes and s!=t,"Origen y destino distintos requeridos.")
            for u in nodes:
                if u not in [s,t]: E.append([int(a==u)-int(b==u) for a,b,w in es]); f.append(0)
            c=[int(b==s)-int(a==s) for a,b,w in es]; bounds=[(0,w) for a,b,w in es]
        else:
            check(abs(sum(balances.values()))<1e-8 and set(balances)<=set(nodes),"Oferta y demanda deben equilibrarse y corresponder a nodos.")
            for u in nodes: E.append([int(a==u)-int(b==u) for a,b,w in es]); f.append(balances.get(u,0))
            c=[w for a,b,w in es]; bounds=[(0,float(r[3])) for r in edges]
        sol=opt(c,[],[],E,f,bounds); chosen=[i for i,v in enumerate(sol.x) if v>1e-8]
        metrics={"Flujo máximo" if mode=='flujo' else "Costo mínimo":float(-sol.fun if mode=='flujo' else sol.fun)}
        tables=[tab("Flujos por arco",["Origen","Destino","Capacidad","Flujo","Costo unitario"],[[a,b,bounds[i][1],sol.x[i],w if mode=='trasbordo' else "—"] for i,(a,b,w) in enumerate(es)])]
        formula="Σ flujo saliente − Σ flujo entrante = balance del nodo"
    return result("Optimización de red",metrics,[step("Modelo",formula,"Arcos seleccionados resaltados en el grafo. Flujo y trasbordo se resuelven con programación lineal.")],tables,graph=dict(nodes=nodes,edges=es,chosen=chosen,directed=mode in ['flujo','trasbordo'] or (mode=='ruta' and d['dirigida'])))
def dynamic(d):
    mode=d['modelo']; C=integer(d['capacidad'],0,5000); rows=[]; picks=[]
    if mode=='red':
        es=[(str(a),str(b),float(w)) for a,b,w in d['arcos']]; nodes=set(a for a,b,w in es)|set(b for a,b,w in es); s=str(d['origen']); t=str(d['destino'])
        check(s in nodes and t in nodes,"Nodos inexistentes.")
        order=[]; remaining=set(nodes)
        while remaining:
            ready=sorted(u for u in remaining if not any(a==u and b in remaining for a,b,w in es))
            check(ready,"La red por etapas no puede tener ciclos.")
            order+=ready; remaining.difference_update(ready)
        V={t:0}; nxt={}
        for u in order:
            if u==t: continue
            options=[(w+V[b],b) for a,b,w in es if a==u and b in V]
            if options: V[u],nxt[u]=min(options); rows.append([u,V[u],nxt[u]])
        check(s in V,"No existe ruta.")
        path=[s]
        while path[-1]!=t: path.append(nxt[path[-1]])
        return result("Red por etapas",{"Costo óptimo":V[s],"Ruta":" → ".join(path)},[step("Bellman","F(u)=min(c(u,v)+F(v))","Evaluación desde el destino hacia el origen.")],[tab("Estados",["Nodo","Valor","Siguiente"],rows)])
    if mode=='mochila':
        options=[[(0,0),(integer(r[1],0,5000),float(r[2]))] for r in d['datos']]; names=[r[0] for r in d['datos']]
    else:
        options=[[(j,float(v)) for j,v in enumerate(r[1:])] for r in d['datos']]; names=[r[0] for r in d['datos']]
    check(len(options)>0 and len(options)*(C+1)<=100000,"Demasiados estados o datos vacíos.")
    V=[0]*(C+1); policies=[]
    for name,opts in zip(names,options):
        check(any(w==0 for w,v in opts),"Cada etapa necesita una opción de cero recursos.")
        new=[]; pol=[]
        for c in range(C+1):
            val,w=max((v+V[c-w],w) for w,v in opts if w<=c); new.append(val); pol.append(w)
        policies.append(pol); V=new; rows.append([name]+V)
    capacity=C
    for name,pol in reversed(list(zip(names,policies))):
        w=pol[capacity]; picks.append([name,w]); capacity-=w
    return result("Política óptima",{"Valor máximo":V[C],"Recursos utilizados":C-capacity},[step("Recurrencia de Bellman","Fᵢ(c)=maxᵤ{valorᵢ(u)+Fᵢ₋₁(c−u)}","Se evalúa cada capacidad y se reconstruyen las elecciones desde la última etapa.")],[tab("Decisiones",["Etapa / objeto","Recursos asignados"],picks[::-1]),tab("Tabla dinámica",["Etapa"]+list(range(C+1)),rows)])
def decisions(d):
    mode=d['modelo']; maximize=d['tipo']=='beneficio'; sign=1 if maximize else -1
    if mode=='equilibrio':
        price=float(d['precio']); cost=float(d['variable']); fixed=float(d['fijo']); check(price>cost and fixed>=0,"Precio superior al costo variable y costo fijo no negativo.")
        q=fixed/(price-cost)
        return result("Punto de equilibrio",{"Unidades":q,"Unidades enteras":math.ceil(q),"Ingresos":q*price},[step("Sustitución","Q = CF / (P − CV)",f"{fixed:g} / ({price:g} − {cost:g}) = {q:g}")],chart=dict(labels=[0,q,2*q],series=[dict(name="Ingresos",values=[0,q*price,2*q*price]),dict(name="Costos",values=[fixed,fixed+q*cost,fixed+2*q*cost])]))
    if mode=='arbol':
        def evaluate(node,depth=0):
            check(depth<20,"Árbol demasiado profundo.")
            name=str(node['nombre']); typ=node['tipo']
            if typ=='hoja': return float(node['valor']),name
            children=node['hijos']; check(children,"Nodo sin hijos.")
            vals=[evaluate(c,depth+1)[0] for c in children]
            if typ=='azar':
                p=arr([c['probabilidad'] for c in children]); check(np.all(p>=0) and np.isclose(p.sum(),1),"Probabilidades deben sumar 1.")
                v=float(p@vals); choice="Valor esperado"
            else:
                check(typ=='decision',"Tipo de nodo inválido."); i=int(np.argmax(sign*arr(vals))); v=vals[i]; choice=children[i]['nombre']
            rows.append([name,typ,v,choice]); return v,choice
        rows=[]; v,ch=evaluate(d['arbol'])
        return result("Árbol de decisión",{"Valor óptimo":v,"Elección":ch},[step("Retroceso","VE = Σ pᵢvᵢ","Resolver de hojas hacia raíz; seleccionar mejor alternativa en nodos de decisión.")],[tab("Evaluación de nodos",["Nodo","Tipo","Valor","Elección"],rows)])
    if mode=='bayes':
        prior=arr(d['probabilidades']); likelihood=arr(d['verosimilitud']); check(prior.ndim==1 and likelihood.shape==prior.shape and np.all(prior>=0) and np.isclose(prior.sum(),1) and np.all((likelihood>=0)&(likelihood<=1)),"Probabilidades inválidas.")
        joint=prior*likelihood; total=joint.sum(); check(total>0,"Evidencia imposible.")
        post=joint/total
        return result("Actualización bayesiana",{"P(evidencia)":total},[step("Bayes","P(Hᵢ|E)=P(E|Hᵢ)P(Hᵢ)/P(E)",f"Normalizador = {total:g}")],[tab("Posteriores",["Estado","Previa","Verosimilitud","Conjunta","Posterior"],[[i+1,*v] for i,v in enumerate(zip(prior,likelihood,joint,post))])])
    names=[r[0] for r in d['matriz']]; M=arr([r[1:] for r in d['matriz']]); check(M.ndim==2 and M.size>0,"Matriz vacía.")
    U=sign*M; alpha=float(d['alfa']); check(0<=alpha<=1,"Alfa entre 0 y 1.")
    regret=U.max(axis=0)-U
    scores={'Laplace':U.mean(axis=1),'Maximin':U.min(axis=1),'Maximax':U.max(axis=1),'Hurwicz':alpha*U.max(axis=1)+(1-alpha)*U.min(axis=1),'Savage':-regret.max(axis=1)}
    p=arr(d['probabilidades'])
    if mode=='riesgo':
        check(p.shape==(M.shape[1],) and np.all(p>=0) and np.isclose(p.sum(),1),"Probabilidades deben sumar 1 y coincidir con los estados.")
        scores={'Valor esperado':U@p}
    rows=[]; metrics={}
    for key,v in scores.items():
        winners=[names[i] for i in range(len(names)) if np.isclose(v[i],v.max())]; metrics[key]=", ".join(winners)
        rows.append([key,*(-v if key=='Savage' else sign*v),", ".join(winners)])
    return result("Evaluación de alternativas",metrics,[step("Criterios","Laplace: promedio • Hurwicz: α mejor + (1−α) peor • Savage: mínimo máximo arrepentimiento","Se usa el sentido de optimización indicado. Se conservan empates.")],[tab("Comparación",["Criterio",*names,"Recomendación"],rows),tab("Matriz de arrepentimientos",["Alternativa",*[f"E{i+1}" for i in range(M.shape[1])]],[[n,*r] for n,r in zip(names,regret)])])
def markov(d):
    mode=d['modelo']; names=d['estados']; P=arr(d['matriz']); n=len(names)
    if mode=='estimar':
        check(P.shape==(n,n) and np.all(P>=0) and np.all(P.sum(axis=1)>0),"Conteos inválidos o fila sin observaciones."); P=P/P.sum(axis=1)[:,None]
    check(0<n<=50 and P.shape==(n,n) and np.all(P>=0) and np.allclose(P.sum(axis=1),1),"Matriz cuadrada: cada fila debe sumar 1.")
    v=arr(d['inicial']); check(v.shape==(n,) and np.all(v>=0) and np.isclose(v.sum(),1),"Vector inicial debe sumar 1.")
    T=integer(d['periodos'],0,500); rows=[v.copy()]
    for _ in range(T): rows.append(rows[-1]@P)
    metrics={str(k):float(x) for k,x in zip(names,rows[-1])}
    A=np.vstack([P.T-np.eye(n),np.ones(n)]); b=np.r_[np.zeros(n),1]; pi=np.linalg.lstsq(A,b,rcond=None)[0]
    unique=np.linalg.matrix_rank(A)==n
    tables=[tab("Matriz de transición",["Estado",*names],[[k,*r] for k,r in zip(names,P)]),tab("Evolución",["Periodo",*names],[[i,*r] for i,r in enumerate(rows)]),tab("Distribución estacionaria"+("" if unique else " (no única)"),["Estado","Probabilidad"],[[k,x] for k,x in zip(names,pi)])]
    reach=P>0
    for k in range(n): reach|=reach[:,k,None]&reach[None,k,:]
    classes=[]
    for i,k in enumerate(names):
        closed=all(not reach[i,j] or reach[j,i] for j in range(n))
        classes.append([k,"Absorbente" if np.isclose(P[i,i],1) else "Recurrente" if closed else "Transitorio"])
    tables.append(tab("Clasificación",["Estado","Tipo"],classes))
    if mode=='llegada':
        j=integer(d['destino'],1,n)-1; others=[i for i in range(n) if i!=j and reach[i,j]]
        h=np.zeros(n); h[j]=1
        if others: h[others]=np.linalg.solve(np.eye(len(others))-P[np.ix_(others,others)],P[others,j])
        sure=[i for i in others if np.isclose(h[i],1)]
        times={j:0}
        if sure: times.update(zip(sure,np.linalg.solve(np.eye(len(sure))-P[np.ix_(sure,sure)],np.ones(len(sure)))))
        tables.append(tab("Primera llegada al destino (tiempo 0 si ya está allí)",["Estado","Probabilidad","Tiempo esperado"],[[k,h[i],times.get(i,"∞")] for i,k in enumerate(names)]))
    if mode=='simulacion':
        count=integer(d['simulaciones'],1,100000); rng=np.random.default_rng(integer(d['semilla'],0,2**32-1)); pop=rng.choice(n,count,p=v/v.sum())
        for _ in range(T):
            forstate=pop.copy()
            for i in range(n):
                mask=forstate==i; pop[mask]=rng.choice(n,mask.sum(),p=P[i]/P[i].sum())
        tables.append(tab("Monte Carlo",["Estado","Analítico","Simulado"],[[k,rows[-1][i],np.mean(pop==i)] for i,k in enumerate(names)]))
    return result("Evolución de estados",metrics,[step("Proyección","vₜ₊₁ = vₜ P","Se multiplica el vector fila por la matriz en cada periodo."),step("Equilibrio","πP = π; Σπᵢ = 1","Distribución única." if unique else "Múltiples distribuciones estacionarias; no se garantiza convergencia.")],tables,chart=dict(labels=list(range(T+1)),series=[dict(name=k,values=[r[i] for r in rows]) for i,k in enumerate(names)]))
def queue(d):
    l=float(d['lambda']); m=float(d['mu']); S=integer(d['servidores'],1,500); N=integer(d['capacidad'],1,5000); n=integer(d['n'],0,5000); mode=d['modelo']; c1=float(d['c1']); c2=float(d['c2']); t=float(d['tiempo'])
    check(l>0 and m>0 and c1>=0 and c2>=0 and t>=0,"Tasas positivas; costos y tiempo no negativos.")
    def calc(s,finite):
        rho=l/(s*m)
        if not finite:
            check(rho<1,"Sistema inestable: λ debe ser menor que Sμ.")
            logs=[i*math.log(l/m)-math.lgamma(i+1) for i in range(s+1)]
            p0=math.exp(-logsumexp(logs[:-1]+[logs[-1]-math.log1p(-rho)]))
            wait=math.exp(logs[-1]+math.log(p0)-math.log1p(-rho)) if p0>0 else math.exp(logs[-1]-logsumexp(logs[:-1]+[logs[-1]-math.log1p(-rho)])-math.log1p(-rho))
            lq=wait*rho/(1-rho); L=lq+l/m; eff=l
            pn=math.exp((n*math.log(l/m)-math.lgamma(min(n,s)+1)-max(0,n-s)*math.log(s))-logsumexp(logs[:-1]+[logs[-1]-math.log1p(-rho)]))
            block=0
            rate=s*m-l
            delta=rate-m
            tail_system=math.exp(-m*t)*(1+wait*m*t) if abs(delta)<1e-9*max(rate,m) else math.exp(-m*t)+wait*m*(math.exp(-m*t)-math.exp(-rate*t))/delta
        else:
            check(N>=s,"N debe ser mayor o igual a S.")
            logs=[i*math.log(l/m)-math.lgamma(min(i,s)+1)-max(0,i-s)*math.log(s) for i in range(N+1)]
            p=np.exp(np.array(logs)-logsumexp(logs)); p0=p[0]; block=p[-1]; L=float(np.arange(N+1)@p); lq=float(np.maximum(np.arange(N+1)-s,0)@p); eff=l*float(p[:-1].sum()); pn=p[n] if n<=N else 0; wait=None
        return {'ρ':rho,'P0':p0,'Pn':pn,'L':L,'Lq':lq,'W':L/eff,'Wq':lq/eff,'λ efectiva':eff,'PN (bloqueo)':block,'CE':c1*lq,'CS':c2*s,'CT':c1*lq+c2*s,**({'P(esperar)':wait,'P(wq > t)':wait*math.exp(-(s*m-l)*t),'P(w > t)':tail_system,'P(wq = 0)':1-wait} if wait is not None else {})}
    if mode=='optimo':
        maxs=integer(d['maximo'],1,500); rows=[]; valid=[]
        for s in range(1,maxs+1):
            if l>=s*m: rows.append([s,l/(s*m),"Inestable","—","—","—"]); continue
            a=calc(s,False); rows.append([s,a['ρ'],a['Lq'],a['CE'],a['CS'],a['CT']]); valid.append((a['CT'],s))
        check(valid,"Ningún servidor evaluado es estable.")
        cost,s=min(valid)
        return result("Optimización de servidores",{"Servidores óptimos (rango)":s,"Costo total mínimo":cost},[step("Condición","λ < Sμ","Se descartan sistemas inestables."),step("Costos","CT = C₁Lq + C₂S",f"Se comparan 1 a {maxs} servidores; mínimo en S={s}.")],[tab("Evaluación",["S","ρ","Lq","CE","CS","CT"],rows)],chart=dict(labels=[s for c,s in valid],series=[dict(name="Costo total",values=[c for c,s in valid])]))
    s=1 if mode in ['mm1','mm1n'] else S; finite=mode in ['mm1n','mmsn']; a=calc(s,finite)
    steps=[step("Utilización","ρ = λ/(Sμ)",f"{l:g}/({s} × {m:g}) = {a['ρ']:.8g}"),step("Probabilidad base","P₀ = 1 / Σ Cₙ" if finite else "P₀ = [Σₙ₌₀ˢ⁻¹ (λ/μ)ⁿ/n! + (λ/μ)ˢ/(S!(1−ρ))]⁻¹",f"P₀ = {a['P0']:.8g}"),step("Promedios","Lq = Σ max(n−S,0)Pₙ" if finite else "Lq = P(esperar)ρ/(1−ρ)",f"Lq = {a['Lq']:.8g}; L = {a['L']:.8g}"),step("Ley de Little","W = L/λ̄; Wq = Lq/λ̄",f"W = {a['W']:.8g}; Wq = {a['Wq']:.8g}"),step("Costos","CT = C₁Lq + C₂S",f"CT = {a['CT']:.8g}")]
    return result("Indicadores de cola",a,steps,[tab("Tiempos y costos por unidad de tiempo",["Indicador","Valor"],a.items())])
SOLVERS={'metas':goals,'redes':network,'dinamica':dynamic,'decisiones':decisions,'markov':markov,'colas':queue}
