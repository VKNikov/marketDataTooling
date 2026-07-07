import React from 'react';

interface State {
  error: Error | null;
  errorInfo: React.ErrorInfo | null;
}

export class ErrorBoundary extends React.Component<
  { children: React.ReactNode },
  State
> {
  state: State = { error: null, errorInfo: null };

  static getDerivedStateFromError(error: Error): Partial<State> {
    return { error };
  }

  componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
    // eslint-disable-next-line no-console
    console.error('[ErrorBoundary] caught:', error, errorInfo);
    this.setState({ error, errorInfo });
  }

  render() {
    if (this.state.error) {
      return (
        <div className="min-h-screen bg-slate-900 text-slate-100 p-8">
          <div className="max-w-4xl mx-auto bg-red-950/40 border border-red-700 rounded-lg p-6">
            <h1 className="text-2xl font-bold text-red-300 mb-4">
              ⚠️ Runtime error caught by ErrorBoundary
            </h1>
            <div className="mb-4">
              <div className="text-sm text-slate-400 mb-1">Error:</div>
              <div className="text-red-200 font-mono text-sm mb-3">
                {String(this.state.error.name)}: {this.state.error.message}
              </div>
              <div className="text-sm text-slate-400 mb-1">Component stack (top of the tree):</div>
              <pre className="text-xs text-slate-300 bg-slate-900/60 p-3 rounded overflow-auto whitespace-pre-wrap">
                {this.state.errorInfo?.componentStack || '(no component stack)'}
              </pre>
              {this.state.error.stack && (
                <>
                  <div className="text-sm text-slate-400 mb-1 mt-3">Stack:</div>
                  <pre className="text-xs text-slate-300 bg-slate-900/60 p-3 rounded overflow-auto whitespace-pre-wrap">
                    {this.state.error.stack}
                  </pre>
                </>
              )}
            </div>
            <button
              onClick={() => this.setState({ error: null, errorInfo: null })}
              className="px-4 py-2 bg-red-700 hover:bg-red-600 rounded text-sm"
            >
              Reset and try again
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}