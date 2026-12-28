# The function of a script that turns a request of the database into a promise of its result.
RESULT_OF = """request => new Promise((resolve, reject) => {
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
})"""
