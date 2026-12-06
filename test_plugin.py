from aquascope import registry                       # charge ton registre
from aquascope.collectors.base import BaseCollector  # classe mère des collecteurs


class FakeCollector(BaseCollector):                  # faux collecteur
    def fetch_raw(self, **kwargs):                   # méthode obligatoire
        return []                                    # ne télécharge rien

    def normalise(self, raw):                        # méthode obligatoire
        return []                                    # aucun enregistrement


registry.discover_collectors = lambda: {             # remplace la découverte du membre 1 par un résultat fixe
    "fake_src": {"collector": FakeCollector,         # un plugin valide
                 "metadata": {"label": "F", "region": "R", "description": "D"}},
    "usgs": {"collector": FakeCollector,             # une collision avec une source intégrée
             "metadata": {"label": "X", "region": "R", "description": "D"}},
}
registry.register_plugin_sources()                   # relance ton code avec ces faux plugins

print("fake_src" in registry.source_keys())          # True attendu : plugin ajouté
print(registry.SOURCES["usgs"].label)                # "USGS Water Data" attendu : intégrée conservée
print(registry.build_collector("fake_src"))          # <FakeCollector ...> attendu : instance créée