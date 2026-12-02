import pickle, numpy as np
def _reconstruct_array(fun, args, arr_state, aval_state):
    v = fun(*args); v.__setstate__(arr_state); return np.asarray(v)   # drop old-JAX aval state (named_shape)
class U(pickle.Unpickler):
    def find_class(self, mod, name):
        if name == "_reconstruct_array":
            return _reconstruct_array
        return super().find_class(mod, name)
d = U(open("epoch_044000.pkl", "rb")).load()
print(type(d), list(d.keys()) if isinstance(d, dict) else "")
import jax
p = jax.tree_util.tree_map(np.asarray, d["params"])
leaves = jax.tree_util.tree_leaves(p); print("param leaves", len(leaves), "total", sum(l.size for l in leaves))
pickle.dump({"params": p}, open("epoch_044000_params.pkl", "wb")); print("saved")
