import pyximport;

pyximport.install(
    # pyimport=True,
    pyimport=True, pyximport=True, language_level='3str', )

from .friendly import cast
