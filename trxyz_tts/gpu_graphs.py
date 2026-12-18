"""Opt-in EMA 1.1.2 graph policy. Upstream math and padding remain authoritative."""
from collections import Counter, OrderedDict
from threading import RLock

class GraphUnavailable(Exception):
    pass

class _Stage:
    def __init__(self, bank, stage):
        self.bank, self.stage = bank, stage
    def __getitem__(self, shape):
        return lambda **args: self.bank.replay(self.stage, shape, args)

class BoundedGraphs:
    """Lazy native CUDA captures, separate pools, fixed batch 1 and padded buckets.
    Memory limits are soft: an individual capture can transiently exceed the cap.
    No capture is shared between concurrent calls; upstream Engine.lock also serializes.
    """
    def __init__(self, engine, max_graphs=10, budget_mib=1024, free_floor_mib=768):
        import torch
        from ema_lightning.graphs import Graphs
        if engine.device.type != "cuda": raise ValueError("CUDA required")
        if not 1 <= max_graphs <= 10 or budget_mib < 64 or free_floor_mib < 256:
            raise ValueError("Invalid graph limits")
        self.engine=engine
        self.device=engine.device
        self.max_graphs=max_graphs
        self.budget=budget_mib*1048576
        self.floor=free_floor_mib*1048576
        self.records=OrderedDict()
        self.blocked=set()
        self.stats=Counter()
        self.lock=RLock()
        self.layout=object.__new__(Graphs)
        self.layout.sizes=[1]
        for name in ("text","sound","decode"):
            setattr(self.layout,name,_Stage(self,name))
        self.base_alloc=torch.cuda.memory_allocated(self.device)
        self.base_reserved=torch.cuda.memory_reserved(self.device)

    def _function(self, stage):
        if stage=="text":return self.engine.model.text_stage
        if stage=="sound":return self.engine.model.sound_stage
        return lambda z,lengths:self.engine.decoder(z.transpose(1,2),lengths)

    def _evict(self):
        import torch
        self.records.popitem(last=False)
        self.stats["evictions"]+=1
        torch.cuda.synchronize(self.device)
        torch.cuda.empty_cache()

    def replay(self, stage, shape, args):
        import torch
        from ema_lightning.graphs import Recorded
        key=(stage,*shape)
        if key in self.blocked:raise GraphUnavailable("previously rejected bucket")
        if key not in self.records:
            while len(self.records)>=self.max_graphs:self._evict()
            free,_=torch.cuda.mem_get_info(self.device)
            if free<self.floor or max(torch.cuda.memory_allocated(self.device)-self.base_alloc,torch.cuda.memory_reserved(self.device)-self.base_reserved)>=self.budget:
                self.stats["memory_denials"]+=1
                raise GraphUnavailable("VRAM budget")
            fn=self._function(stage)
            # Compare graph output to eager output using these exact padded inputs.
            with torch.cuda.device(self.device),torch.no_grad():
                plain=fn(**args)
                ref=tuple(x.detach().clone() for x in plain) if isinstance(plain,tuple) else (plain.detach().clone(),)
                del plain
                record=Recorded(fn,{k:v.detach().clone() for k,v in args.items()},torch.cuda.graph_pool_handle())
                actual=record(**args)
                actual=actual if isinstance(actual,tuple) else (actual,)
                for a,b in zip(actual,ref,strict=True):
                    if not torch.isfinite(a).all() or (a-b).abs().max().item()>0.01:
                        self.blocked.add(key)
                        self.stats["parity_denials"]+=1
                        raise GraphUnavailable("capture parity")
                del actual,ref
                if max(torch.cuda.memory_allocated(self.device)-self.base_alloc,torch.cuda.memory_reserved(self.device)-self.base_reserved)>self.budget or torch.cuda.mem_get_info(self.device)[0]<self.floor:
                    self.stats["memory_denials"]+=1
                    self.blocked.add(key)
                    del record
                    torch.cuda.empty_cache()
                    raise GraphUnavailable("post-capture VRAM budget")
                self.records[key]=record
                self.stats["captures"]+=1
        self.records.move_to_end(key)
        self.stats["hit_"+stage]+=1
        return self.records[key](**args)

    def run(self,stage,**args):
        import torch
        with self.lock,torch.cuda.device(self.device),torch.no_grad():
            try:
                out=self.layout.run(stage,**args)
            except GraphUnavailable:
                out=None
            if out is None:self.stats["fallback_"+stage]+=1
            return out

    def snapshot(self):
        import torch
        return {"stats":dict(self.stats),"keys":[list(k) for k in self.records],"allocated_mib":torch.cuda.memory_allocated(self.device)/1048576,"reserved_mib":torch.cuda.memory_reserved(self.device)/1048576,"budget_mib":self.budget/1048576}

def configure(model,mode="bounded",max_graphs=10,budget_mib=1024):
    import importlib.metadata
    if importlib.metadata.version("ema-lightning")!="1.1.2":
        raise RuntimeError("Experimental adapter requires EMA 1.1.2")
    if model.device.type!="cuda":raise RuntimeError("Experimental graph mode requires CUDA")
    if mode not in ("bounded","eager"):raise ValueError("Unknown mode")
    # No production autotuning/cache writes; one request batch for accessibility.
    model._batch_size=1
    if mode=="bounded":
        model._engine.graphs=BoundedGraphs(model._engine,max_graphs,budget_mib)
    return model
