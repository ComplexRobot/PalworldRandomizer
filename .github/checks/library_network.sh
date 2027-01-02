# Sourced by npm_faults.sh, library_licenses.sh and download.sh, which add the words of their own tools.

# The words by which Node.js names a network fault, as an extended regular expression.
network_fault="ENOTFOUND|EAI_AGAIN|ECONNREFUSED|ECONNRESET|ETIMEDOUT|ENETUNREACH|EHOSTUNREACH|socket hang up"

# The words by which npm and NuGet name a network fault or a fault of the server, which library_licenses.sh and
# download.sh add.
registry_fault="code E5[0-9][0-9]|Connection refused|Connection reset|timed out|does not indicate success: 5"
