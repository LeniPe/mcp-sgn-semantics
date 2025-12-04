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


def build_trait_query(trait_label_list, n=20):
    # Build repeated FILTER + triple patterns
    trait_blocks = []
    for i, trait in enumerate(trait_label_list):
        trait_lower = trait.lower()
        block = f"""
            # Trait {i + 1}
            ?taxon_uri RO:0002200 ?trait{i} .
            ?trait{i} rdfs:label ?label{i} .
            FILTER(CONTAINS(LCASE(STR(?label{i})), "{trait_lower}"))
        """
        trait_blocks.append(block)

    trait_block_str = "\n".join(trait_blocks)

    query = f"""
        PREFIX FLOPO: <http://purl.obolibrary.org/obo/FLOPO_>
        PREFIX RO: <http://purl.obolibrary.org/obo/RO_>
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

        SELECT DISTINCT ?species_name ?taxon_uri
        WHERE {{
          GRAPH <http://semantics.senckenberg.de/wopo> {{
            ?taxon_uri rdfs:label ?species_name .

            {trait_block_str}
          }}
        }}
        LIMIT {n}
    """

    return query


def query_traits(trait_label_list: list[str], n=10):
    trait_label_query = build_trait_query(trait_label_list, n)
    sparql_url = config.base_url
    result = query_sparql(trait_label_query, sparql_url)
    return result


@mcp.tool()
def listTraitsOfSpecies(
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


@mcp.tool()
def listSpeciesWithTrait(trait_label_list: list[str], max_species: int = 10):
    """
    Capability:
        Query the Senckenberg FLOPO knowledge base for species that have ALL traits
        specified in trait_label_list.

    Input:
        trait_label_list (list[str]):
            A list of canonical FLOPO trait labels.

            Each item in the list must be a FLOPO-style "[structure] [quality]" label.
            Example: "leaf ovate", "flower white", "fruit round".

            NOTE:
                The user may provide natural-language descriptions (NLQ) such as
                "white flowers" or "round fruits". Before calling this tool, another
                process must convert them into canonical FLOPO format.

                Canonicalization rule:
                    NLQ form:      "[quality] [structure]" (plural allowed)
                    FLOPO format:  "[singular structure] [quality]"

                Examples:
                    "white flowers"  → "flower white"
                    "green leaves"   → "leaf green"
                    "round fruits"   → "fruit round"

            This tool assumes trait_label_list already contains the canonicalized labels.

        max_species (int):
            Maximum number of species to return. Default = 10.

    Behavior:
        The tool constructs a SPARQL query that requires the species to match
        ALL trait labels in trait_label_list (logical AND). For each trait,
        the query adds:
            - A triple connecting the taxon to a FLOPO term.
            - A FILTER checking the FLOPO label contains the canonical text.

    Returns:
        dict:
            A JSON-serializable dictionary containing the SPARQL endpoint results.

    Example:
        Input:
            trait_label_list = ["leaf ovate", "stem glabrous"]
            max_species = 5

        Meaning:
            Return species that have BOTH:
                - an ovate leaf trait
                - a glabrous (hairless) stem trait

        The generated SPARQL requires the species to match both traits simultaneously.
    """

    return query_traits(trait_label_list, max_species)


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
