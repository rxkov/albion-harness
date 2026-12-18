from __future__ import annotations

from pathlib import Path

import httpx
import typer
import uvicorn

from albion_harness import __version__
from albion_harness.api import create_app
from albion_harness.cache import Cache
from albion_harness.config import Settings
from albion_harness.items import Catalog

app = typer.Typer(help="Albion Harness — dashboard local de mercado")
catalog_app = typer.Typer(help="Catálogo de itens (Gameinfo)")
app.add_typer(catalog_app, name="catalog")


@app.command()
def serve(
    host: str = typer.Option("0.0.0.0", help="Interface de escuta (0.0.0.0 = LAN)"),
    port: int = typer.Option(8765, help="Porta HTTP"),
    db: Path = typer.Option(Path("data/harness.db"), help="Caminho do SQLite"),
) -> None:
    """Sobe o servidor web (dashboard + API)."""
    data_dir = Path(db).parent
    settings = Settings.from_env(db_path=Path(db), data_dir=data_dir)
    settings = Settings(**{**settings.__dict__, "port": port})
    web = create_app(settings)
    typer.echo(f"albion-harness {__version__}")
    if settings.token:
        typer.echo("token:   exigido (HARNESS_TOKEN definido)")
    else:
        typer.echo("token:   aberto na LAN (defina HARNESS_TOKEN para exigir)")
    typer.echo(f"Mac:     http://127.0.0.1:{port}/")
    typer.echo(f"LAN:     http://<ip-do-mac>:{port}/  (ex.: http://192.168.15.4:{port}/)")
    uvicorn.run(web, host=host, port=port, log_level="info")


@catalog_app.command("sync")
def catalog_sync(
    db: Path = typer.Option(Path("data/harness.db"), help="Caminho do SQLite"),
) -> None:
    """Popula/atualiza o catálogo de itens a partir do Gameinfo."""
    settings = Settings.from_env(db_path=Path(db))
    cache = Cache(settings.db_path)
    client = httpx.Client(timeout=15.0, headers={"Accept-Encoding": "gzip"})
    catalog = Catalog(cache, client, settings.gameinfo_base, min_interval=1.0)
    count = catalog.sync()
    typer.echo(f"itens no catálogo: {count}")


@catalog_app.command("search")
def catalog_search(
    q: str = typer.Argument(..., help="Nome PT-BR/EN ou ID"),
    db: Path = typer.Option(Path("data/harness.db"), help="Caminho do SQLite"),
) -> None:
    """Busca itens no catálogo local."""
    settings = Settings.from_env(db_path=Path(db))
    cache = Cache(settings.db_path)
    client = httpx.Client(timeout=15.0, headers={"Accept-Encoding": "gzip"})
    catalog = Catalog(cache, client, settings.gameinfo_base, min_interval=1.0)
    for item in catalog.search(q):
        typer.echo(f"{item['unique_name']:<14} T{item['tier']}  {item['name_pt']}")
