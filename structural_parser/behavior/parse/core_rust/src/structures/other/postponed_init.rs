use pyo3::prelude::*;
use pyo3::types::PyTuple;
use crate::base_traits::DefaultId;
use crate::terminal::token::Token;

#[derive(PartialEq, Eq, Clone, Debug)]
pub enum Arg {
    String(String),
    PostponedInit(PostponedInit),
    Token(Token),
}

//Implements ToPyObject
#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct PostponedInit {
    #[pyo3(get)]
    pub(crate) id: DefaultId,
    pub(crate) items: Vec<Arg>,
}

#[pymethods]
impl PostponedInit {
    #[getter]
    pub fn args(&self) -> Vec<PyObject> {
        let gil = Python::acquire_gil();
        let py = gil.python();
        self.items
            .iter()
            .map(|arg| match arg {
                Arg::String(s) => s.to_object(py),
                Arg::PostponedInit(p) => p.to_object(py),
                Arg::Token(t) => t.value.to_object(py),
            })
            .collect()
    }

    #[new]
    pub fn new(id: DefaultId, items: Vec<PyObject>) -> Self {
        let gil = Python::acquire_gil();
        let py = gil.python();
        let mut args = Vec::new();
        for item in items {
            if let Ok(s) = item.extract::<String>(py) {
                args.push(Arg::String(s));
            } else if let Ok(p) = item.extract::<PostponedInit>(py) {
                args.push(Arg::PostponedInit(p));
            } else {
                panic!("Invalid argument");
            }
        }
        PostponedInit { id, items: args }
    }
}

impl ToPyObject for PostponedInit {
    fn to_object(&self, py: Python) -> PyObject {
        let args = PyTuple::new(py, self.args());
        let py_class = py.get_type::<PostponedInit>();
        py_class.call1((self.id, args)).unwrap().into()
    }
}
