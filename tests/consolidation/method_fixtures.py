"""Current method declarations for kernel tests; no installed runtime or registry."""
from jaxatari_harness.configuration import method_profile
from jaxatari_harness.recipes import ResolvedRecipe, canonical


def recipe(method='a32', *, game='frostbite', model='fixture', reasoning_effort='fixture'):
    return ResolvedRecipe(canonical({'schema_version':1,'profile':method_profile(method,game),
                                    'model':model,'reasoning_effort':reasoning_effort}))
