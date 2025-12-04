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

def query_traits(trait_label: str, n=10):   
    trait_label_query = f"""
        
        PREFIX FLOPO: <http://purl.obolibrary.org/obo/FLOPO_>
        PREFIX RO: <http://purl.obolibrary.org/obo/RO_>
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

        SELECT DISTINCT ?species_name ?taxon_uri ?trait_label

        WHERE {{
        GRAPH <http://semantics.senckenberg.de/wopo> {{
            ?FLOPO_term rdfs:label ?trait_label .
            FILTER (CONTAINS(LCASE(STR(?trait_label)), "{trait_label.lower()}"))
            ?taxon_uri RO:0002200 ?FLOPO_term .
            ?taxon_uri rdfs:label ?species_name .
        }}
        }}
        LIMIT {n}
    """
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
def listSpeciesWithTrait(trait_label: str, max_species:int = 10):
    """
    Capability: Generates SPARQL queries for the Senckenberg FLOPO knowledge base

    Arguments:
        taxon_label (str):
            Text to search for species having a particular trait. Transform trait input in three steps:
            1. Input Handling (Natural Language Query - NLQ): When the user asks for a trait based on a descriptive phrase (e.g., "white flowers," "green leaves," "round fruits"), the system must identify the Structure (Noun) and the Quality (Adjective).                                                                       

            2. Internal Transformation (Canonicalization): The system must transform the NLQ phrase into the canonical data format used in the rdfs:label of the FLOPO terms.                                                
                                                                                                                    
                Transformation: [Quality] [Structure] (from NLQ) → [Singular Structure] [Quality] (for data).                                                                                                              
                Example: "white flowers" → "flower white"                                                                                                                   
                Example: "green leaves" → "leaf green"    

           3. Query Construction: The transformed literal is used to call the QueryTraitsSpecies function.

        n (int):
            Number of traits to return. Default 10.

    Returns:
        dict:
            Query results in JSON format as returned by the SPARQL endpoint.


    Service Goal: Translate user requests for [Quality] [Structure] into the required "[Structure] [Quality]" literal for accurate filtering of FLOPO terms.
    """

    return query_traits(trait_label, max_species)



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
