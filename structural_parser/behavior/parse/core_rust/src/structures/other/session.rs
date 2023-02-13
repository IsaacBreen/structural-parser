use std::collections::HashMap;

#[derive(PartialEq, Eq, Default, Debug)]
pub struct Session {
    // Hits maps strings to integers
    pub hits: HashMap<String, i32>,
}

impl Session {
    pub fn register_hit(&mut self, key: &str) {
         //let count = self.hits.get(key).unwrap_or(&0);
         //self.hits.insert(key.to_string(), count + 1);
    }

    pub fn pretty_print(&self) {
        // Print hits in alphabetical order
        let mut keys: Vec<&String> = self.hits.keys().collect();
        keys.sort();
        println!("Hits:");
        for key in keys {
            println!("{}: {}", key, self.hits.get(key).unwrap());
        }
    }

    pub fn set_stat(&mut self, key: &str, value: i32) {
        //self.hits.insert(key.to_string(), value);
    }

    pub fn get_stat(&self, key: &str) -> i32 {
        //*self.hits.get(key).unwrap_or(&0)
        0
    }
}
