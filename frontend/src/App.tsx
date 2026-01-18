/**
 * Main App component with routing.
 */
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { ApolloProvider } from '@apollo/client';
import { client } from './lib/apollo';
import { AppLayout } from './components/layout/AppLayout';
import Dashboard from './components/Dashboard';
import ProjectList from './components/projects/ProjectList';
import TaskBoard from './components/tasks/TaskBoard';

function App() {
  // Set default organization if not set
  if (!localStorage.getItem('organizationSlug')) {
    localStorage.setItem('organizationSlug', 'acme-corp');
  }

  return (
    <ApolloProvider client={client}>
      <Router>
        <AppLayout>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/projects" element={<ProjectList />} />
            <Route path="/projects/:projectId" element={<TaskBoard />} />
          </Routes>
        </AppLayout>
      </Router>
    </ApolloProvider>
  );
}

export default App;
