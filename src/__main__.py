from . import cli

def main (argv: list[str] | None = None):
    cli.run(argv)

if __name__=="__main__":
    main()