from mcp.server.fastmcp import FastMCP
from .config import SemanticsConfig

from typing import Dict, Any, Union, List
from SPARQLWrapper import SPARQLWrapper, JSON, SPARQLExceptions

config = SemanticsConfig()
mcp = FastMCP("SGN Semantics Query Server", host=config.host, port=8000)


def query_sparql(query_string: str, sparql_url: str) -> Dict[str, Any]:
    """Execute a SPARQL query and return the results"""
    sparql = SPARQLWrapper(sparql_url)
    sparql.setReturnFormat(JSON)
    try:
        sparql.setQuery(query_string)
        results = sparql.query().convert()
        return results
    except SPARQLExceptions.EndPointNotFound:
        return {"error": "SPARQL endpoint not found."}
    except Exception as e:
        return {"error": f"Query error: {str(e)}"}


def query_species(species_name: str, n=10):
    species_query = f"""
    PREFIX FLOPO: <http://purl.obolibrary.org/obo/FLOPO_>
    PREFIX RO: <http://purl.obolibrary.org/obo/RO_>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

    SELECT DISTINCT ?taxon_uri ?species_name ?trait
    WHERE {{
    GRAPH <http://semantics.senckenberg.de/wopo> {{
        ?taxon_uri rdfs:label ?species_name ;
                RO:0002200 ?FLOPO_term .
        ?FLOPO_term rdfs:label ?trait .

        FILTER (CONTAINS(LCASE(STR(?species_name)), "{species_name.lower()}"))
    }}
    }}
    LIMIT {n}
    """
    sparql_url = config.base_url
    species_traits = query_sparql(species_query, sparql_url)
    return species_traits


@mcp.tool()
def QuerySpeciesTraits(
    species_name: str, max_traits: int = 10
) -> Union[Dict[str, Any], List[Dict[str, Any]]]:
    """
    Tool to query plant traits from the Senckenberg WoPo SPARQL endpoint.

    This tool performs a **partial, case-insensitive search** on species labels
    using a `CONTAINS` filter. This means that the `species_name` argument does
    not need to be a full Latin binomial. You may provide:

    - a complete species name (e.g., "Quercus robur")
    - a substring or stub of a name (e.g., "clerod", "robu")

    Any taxon whose label contains the given text will be returned.
    If none are returned you may try again with a likely valid stub of the provided species name.

    Infer the correct latin species names from the user query to make it most relevant for the user.
    Correct typos!
    Specifiy the number of traits to return (n).

    Arguments:
        species_name (str):
            Text to search for within species labels. This can be a full species
            name, a genus name, or a partial string.
        max_traits (int):
            Number of traits to return. Default 10.

    Returns:
        dict:
            Query results in JSON format as returned by the SPARQL endpoint.
    """

    return query_species(species_name, max_traits)


if __name__ == "__main__":
    mcp.run()


def main() -> None:
    """Main entry point for the MCP server."""
    if config.run_mode == "stdio":
        mcp.run()
    else:
        mcp.run(transport="streamable-http")


if __name__ == "__main__":
    main()
