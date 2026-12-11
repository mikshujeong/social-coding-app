"""Exception types shared by the app and its feature plug-ins."""


class AppError(Exception):
    """Base class for errors the CLI reports to the user in a friendly way."""


class IPLookupError(AppError):
    """A REST API call to the IP / geolocation service failed."""


class NetconfError(AppError):
    """A NETCONF session or RPC to the network device failed."""
