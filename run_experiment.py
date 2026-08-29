"""Counterfactual teacher, complete rollouts, and DAgger-style distillation."""
from __future__ import annotations

import argparse, importlib.util, json
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.tree import DecisionTreeClassifier

from seaquest_experiment.contracts import RegimeLabel, TeacherLabel
from seaquest_experiment.events import ManualGoalEvents
from seaquest_experiment.metrics import EpisodeMetrics, summarize
from seaquest_experiment.object_env import SearchEnvironment
from seaquest_experiment.temporal import TemporalStateBuilder

ACTIONS = ("FIRE", "UPFIRE", "DOWNFIRE", "LEFTFIRE", "RIGHTFIRE",
           "UPLEFTFIRE", "UPRIGHTFIRE", "DOWNLEFTFIRE", "DOWNRIGHTFIRE")


def live(b):
    return [t for t in b["tracks"] if t["missed_steps"] == 0]


def features(b):
    ts = live(b); p = next((t for t in ts if t["category"] == "Player"), None)
    if p is None: p = {"x":76,"y":46,"vx":0,"vy":0}
    oxy = next((t["value"] for t in ts if t["category"] == "OxygenBar"), 64) or 0
    carried = sum(t["category"] == "CollectedDiver" for t in ts)
    def nearest(categories):
        xs=[t for t in ts if t["category"] in categories]
        return min(xs,key=lambda t:abs(t["x"]-p["x"])+abs(t["y"]-p["y"]),default=None)
    d=nearest({"Diver"}); h=nearest({"Shark","Submarine","EnemyMissile"})
    def rel(t):
        return [0,0,0,0,0] if t is None else [1,t["x"]-p["x"],t["y"]-p["y"],t["vx"],t["vy"]]
    return np.asarray([p["x"],p["y"],p["vx"],p["vy"],oxy,carried,
                       b["episode_step"]%180/180,*rel(d),*rel(h)],dtype=float)


def obs_stats(obs):
    cats=[o.category for o in obs.objects]
    lives=next((o.value for o in obs.objects if o.category=="Lives"),0) or 0
    oxy=next((o.value for o in obs.objects if o.category=="OxygenBar"),0) or 0
    p=next((o for o in obs.objects if o.category=="Player"),None)
    return cats.count("CollectedDiver"), float(lives), float(oxy), p


class CloneTeacher:
    def __init__(self,horizon=7): self.horizon=horizon
    def label(self, belief, environment):
        root=environment.clone_state(); base=obs_stats(environment.restore_state(root)); vals={}
        for ai,a in enumerate(ACTIONS):
            environment.restore_state(root); reward=0.; done=False; final=None
            for k in range(self.horizon):
                tr=environment.step(a); reward += tr.reward; final=tr.observation
                if tr.done: done=True; break
            c,l,o,p=obs_stats(final); bc,bl,bo,bp=base
            value=reward + 180*(c-bc) + 550*(l-bl)
            if done: value-=1200
            if p is None: value-=80
            if c>=6: value += 3*(150-p.y if p else 0)
            elif o<12 and c>0: value += 2*(150-p.y if p else 0)
            elif p is not None and p.y<25: value-=120
            # Prefer safe separation from visible colliders at the branch leaf.
            if p is not None:
                for x in final.objects:
                    if x.category in {"Shark","Submarine","EnemyMissile"}:
                        if abs(x.x-p.x)<22 and abs(x.y-p.y)<10: value-=160
            vals[ai]=float(value) - ai*1e-4
        environment.restore_state(root)
        order=sorted(vals,key=vals.get,reverse=True)
        return TeacherLabel(action=order[0],action_values=vals,
                            margin=vals[order[0]]-vals[order[1]],
                            diagnostics={"action_name":ACTIONS[order[0]]})


class TreeStudent:
    def __init__(self, tree): self.tree=tree
    def reset(self): pass
    def act(self,b): return ACTIONS[int(self.tree.predict(features(b)[None])[0])]


def load_policy(path):
    spec=importlib.util.spec_from_file_location("candidate",path); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m.make_policy


def rollout(seed, actor, teacher=None, collect=False, teacher_execute=True, max_steps=5000):
    events=[]; losses=0; ret=0.; rows=[]; outcome="guard"
    with SearchEnvironment(seed=seed) as env:
        obs=env.reset(); tb=TemporalStateBuilder(); goals=ManualGoalEvents(); goals.reset(obs); actor.reset(); prev=None
        for step in range(1,max_steps+1):
            b=tb.update(obs,prev,action_meanings=env.action_meanings); student_action=actor.act(b)
            if teacher is not None:
                lab=teacher.label(b,env); action=ACTIONS[lab.action] if teacher_execute else student_action
                if collect: rows.append((features(b).tolist(),lab.action,student_action,lab.margin,b["episode_step"]))
            else: action=student_action
            tr=env.step(action); ret+=tr.reward; es=goals.update(tr.observation,reward=tr.reward); events.extend(es)
            losses += int(sum(e.value for e in es if e.kind=="failure" and e.name=="life_loss"))
            obs=tr.observation; prev=action
            if tr.terminated: outcome="terminated"; break
            if tr.truncated: outcome="truncated"; break
    deliveries=sum(e.kind=="goal" and e.name=="diver_delivery" for e in events)
    return EpisodeMetrics(seed,ret,step,outcome,tuple(events),losses,catastrophe=deliveries==0),rows


def regime_summary(episodes,mode,role):
    return summarize(episodes,RegimeLabel(clone_mode=mode,seed_role=role,seeds=tuple(e.seed for e in episodes),artifact_eligible=False,
        notes="clone planner reported separately; opaque states used only for branching and root restored"))


def export_tree(tree,path):
    t=tree.tree_
    payload={"children_left":t.children_left.tolist(),"children_right":t.children_right.tolist(),
             "feature":t.feature.tolist(),"threshold":t.threshold.tolist(),
             "value":np.argmax(t.value[:,0,:],axis=1).tolist()}
    source='''"""Clone-free decision tree distilled from counterfactual labels."""\nPOLICY_MANIFEST={"explicit_exceptions":%d}\nACTIONS=%r\nTREE=%r\n\ndef _features(b):\n ts=[t for t in b["tracks"] if t["missed_steps"]==0]; p=next((t for t in ts if t["category"]=="Player"),None) or {"x":76,"y":46,"vx":0,"vy":0}; oxy=next((t["value"] for t in ts if t["category"]=="OxygenBar"),64) or 0; carried=sum(t["category"]=="CollectedDiver" for t in ts)\n def near(cs): return min((t for t in ts if t["category"] in cs),key=lambda t:abs(t["x"]-p["x"])+abs(t["y"]-p["y"]),default=None)\n def rel(t): return [0,0,0,0,0] if t is None else [1,t["x"]-p["x"],t["y"]-p["y"],t["vx"],t["vy"]]\n return [p["x"],p["y"],p["vx"],p["vy"],oxy,carried,b["episode_step"]%%180/180,*rel(near({"Diver"})),*rel(near({"Shark","Submarine","EnemyMissile"}))]\nclass Policy:\n def reset(self): pass\n def act(self,b):\n  x=_features(b); n=0\n  while TREE["children_left"][n]!=-1: n=TREE["children_left"][n] if x[TREE["feature"][n]]<=TREE["threshold"][n] else TREE["children_right"][n]\n  return ACTIONS[TREE["value"][n]]\ndef make_policy(): return Policy()\n'''%(tree.get_n_leaves(),ACTIONS,payload)
    path.write_text(source)


def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--mode",choices=("teacher","dagger"),required=True); ap.add_argument("--seeds",required=True); ap.add_argument("--student",default="policies/temporal_baseline.py"); ap.add_argument("--output",required=True); ap.add_argument("--export",default="policies/distilled.py"); a=ap.parse_args()
    seeds=tuple(map(int,a.seeds.split(','))); teacher=CloneTeacher(); factory=load_policy(Path(a.student))
    if a.mode=="teacher":
        eps=[]
        for s in seeds: e,_=rollout(s,factory(),teacher); eps.append(e); print(s,e.episode_return,e.steps,e.goal_counts,flush=True)
        role = "held_out" if seeds == tuple(range(100, 120)) else "search"
        result=regime_summary(eps,"online_teacher",role)
    else:
        allrows=[]; rounds=[]; actor=factory()
        for rnd,sset in enumerate((seeds[:len(seeds)//2],seeds[len(seeds)//2:])):
            eps=[]; new=[]
            for s in sset:
                e,rows=rollout(s,actor,teacher,True,False); eps.append(e); new+=rows; print('round',rnd,s,e.episode_return,len(rows),flush=True)
            allrows+=new
            X=np.asarray([r[0] for r in allrows]); y=np.asarray([r[1] for r in allrows])
            tree=DecisionTreeClassifier(max_depth=12,min_samples_leaf=8,class_weight="balanced",random_state=2468).fit(X,y)
            agreement=float(np.mean(tree.predict(X)==y)); actor=TreeStudent(tree)
            rounds.append({"round":rnd,"seeds":list(sset),"n_new":len(new),"n_total":len(allrows),"train_agreement":agreement,"student_visited_rollouts":regime_summary(eps,"online_teacher","search")})
        export_tree(tree,Path(a.export)); result={"rounds":rounds,"tree_leaves":int(tree.get_n_leaves()),"tree_depth":int(tree.get_depth()),"examples":len(allrows)}
    Path(a.output).parent.mkdir(parents=True,exist_ok=True); Path(a.output).write_text(json.dumps(result,indent=2)+'\n')

if __name__=="__main__": main()
