package com.archivist.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Chat
import androidx.compose.material.icons.filled.FolderOpen
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Upload
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.navigation.NavDestination.Companion.hierarchy
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import com.archivist.app.ui.importer.ImportScreen
import com.archivist.app.ui.librarian.LibrarianChatScreen
import com.archivist.app.ui.library.LibraryScreen
import com.archivist.app.ui.search.SearchScreen
import com.archivist.app.ui.theme.ArchivistTheme
import dagger.hilt.android.AndroidEntryPoint

private sealed class Destination(val route: String, val label: String) {
    data object Library : Destination("library", "Library")
    data object Search : Destination("search", "Search")
    data object Librarian : Destination("librarian", "Librarian")
    data object Import : Destination("import", "Import")
}

private val destinations = listOf(Destination.Library, Destination.Search, Destination.Librarian, Destination.Import)

@AndroidEntryPoint
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            ArchivistTheme {
                ArchivistApp()
            }
        }
    }
}

@Composable
private fun ArchivistApp() {
    val navController = rememberNavController()

    Scaffold(
        bottomBar = {
            val backStackEntry by navController.currentBackStackEntryAsState()
            val currentRoute = backStackEntry?.destination

            NavigationBar {
                destinations.forEach { destination ->
                    val selected = currentRoute?.hierarchy?.any { it.route == destination.route } == true
                    NavigationBarItem(
                        selected = selected,
                        onClick = {
                            navController.navigate(destination.route) {
                                popUpTo(navController.graph.findStartDestination().id) { saveState = true }
                                launchSingleTop = true
                                restoreState = true
                            }
                        },
                        icon = { Icon(iconFor(destination), contentDescription = destination.label) },
                        label = { Text(destination.label) },
                    )
                }
            }
        }
    ) { padding ->
        NavHost(
            navController = navController,
            startDestination = Destination.Library.route,
            modifier = Modifier.padding(padding),
        ) {
            composable(Destination.Library.route) { LibraryScreen() }
            composable(Destination.Search.route) { SearchScreen() }
            composable(Destination.Librarian.route) { LibrarianChatScreen() }
            composable(Destination.Import.route) { ImportScreen() }
        }
    }
}

private fun iconFor(destination: Destination) = when (destination) {
    Destination.Library -> Icons.Filled.FolderOpen
    Destination.Search -> Icons.Filled.Search
    Destination.Librarian -> Icons.Filled.Chat
    Destination.Import -> Icons.Filled.Upload
}
