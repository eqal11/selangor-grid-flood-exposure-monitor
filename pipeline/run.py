import argparse
from .common import LOG
def main():
    p=argparse.ArgumentParser();p.add_argument('--full',action='store_true');p.add_argument('--seed',action='store_true');a=p.parse_args()
    if a.full:
        from .prepare_sources import main as prepare
        from .fetch_assets import main as fetch
        from .clean_assets import main as clean
        from .static_flood_index import main as static
        prepare();fetch();clean();static()
    from .fetch_levels import main as levels
    from .analyse_exposure import main as analyse
    from .export import main as export
    levels(a.seed);analyse();export();LOG.info('Pipeline completed successfully')
if __name__=='__main__':main()
